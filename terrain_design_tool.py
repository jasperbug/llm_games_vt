"""
地形調校工具 (Terrain Design Tool)
========================================

設計新角色時的視覺化工具。
輸入角色的 Big Five 和依附風格,以及玩家的估算 profile,
即時看到地形圖、吸引子深度、可達結局分佈。

使用方式:
    python terrain_design_tool.py

或者直接用 Python import:
    from terrain_design_tool import generate_terrain_report
    generate_terrain_report(character_profile, player_profile)
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
from matplotlib.patches import FancyBboxPatch
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple
import json

mpl.rcParams['font.family'] = ['Noto Sans CJK JP', 'DejaVu Sans']
mpl.rcParams['axes.unicode_minus'] = False


# =============================================================
# 角色與玩家 Profile 定義
# =============================================================

@dataclass
class BigFive:
    """Big Five 人格五維"""
    neuroticism: float = 0.5       # 神經質
    extraversion: float = 0.5      # 外向性
    openness: float = 0.5          # 開放性
    agreeableness: float = 0.5     # 親和性
    conscientiousness: float = 0.5 # 盡責性


@dataclass
class Attachment:
    """依附風格二維"""
    anxiety: float = 0.5           # 依附焦慮
    avoidance: float = 0.5         # 依附迴避
    
    @property
    def style_label(self) -> str:
        """判斷依附類型"""
        if self.anxiety < 0.4 and self.avoidance < 0.4:
            return "Secure (安全型)"
        elif self.anxiety < 0.4 and self.avoidance >= 0.4:
            return "Dismissive-Avoidant (疏離迴避型)"
        elif self.anxiety >= 0.4 and self.avoidance < 0.4:
            return "Anxious-Preoccupied (焦慮專注型)"
        else:
            return "Fearful-Avoidant (恐懼迴避型)"


@dataclass
class Profile:
    """完整的角色或玩家 profile"""
    name: str
    personality: BigFive
    attachment: Attachment
    
    def summary(self) -> str:
        return f"""
Profile: {self.name}
  人格:
    神經質={self.personality.neuroticism:.2f}, 外向={self.personality.extraversion:.2f}
    開放={self.personality.openness:.2f}, 親和={self.personality.agreeableness:.2f}
    盡責={self.personality.conscientiousness:.2f}
  依附: {self.attachment.style_label}
    anxiety={self.attachment.anxiety:.2f}, avoidance={self.attachment.avoidance:.2f}
        """.strip()


# =============================================================
# 吸引子定義
# =============================================================

@dataclass
class Attractor:
    id: str
    name_zh: str
    center: np.ndarray  # [I, P, C]
    basin_radius: float
    base_depth: float
    depth_function: callable
    required_velocity: str  # "ascending", "descending", "stagnant", "oscillating", "any"
    drama_signature: str
    
    def compute_depth(self, char: Profile, player: Profile) -> float:
        return self.base_depth * self.depth_function(char, player)


# =============================================================
# 相容性計算
# =============================================================

def compute_attachment_compatibility(char_att: Attachment, player_att: Attachment) -> float:
    """
    依附相容性分數 (0-1)
    - 兩個安全型:最高
    - 一方安全:次高(可以穩定另一方)
    - 兩個不安全:看是否形成陷阱
    """
    char_secure = (char_att.anxiety < 0.4 and char_att.avoidance < 0.4)
    player_secure = (player_att.anxiety < 0.4 and player_att.avoidance < 0.4)
    
    if char_secure and player_secure:
        return 0.95
    if char_secure or player_secure:
        return 0.75
    
    # 兩個不安全型
    anxiety_avoidance_clash = max(
        char_att.anxiety * player_att.avoidance,
        char_att.avoidance * player_att.anxiety
    )
    return max(0.1, 0.5 - anxiety_avoidance_clash * 0.4)


def compute_personality_compatibility(char_p: BigFive, player_p: BigFive) -> float:
    """
    人格相容性(某些維度互補好,某些相似好)
    """
    # 外向性差異大 → 互動摩擦
    extraversion_gap = abs(char_p.extraversion - player_p.extraversion)
    
    # 開放性差異大 → 話題不對頻
    openness_gap = abs(char_p.openness - player_p.openness)
    
    # 親和性差異大 → 衝突處理不搭
    agreeableness_gap = abs(char_p.agreeableness - player_p.agreeableness)
    
    # 盡責性差異大 → 信任困難
    conscientiousness_gap = abs(char_p.conscientiousness - player_p.conscientiousness)
    
    total_gap = (
        extraversion_gap * 0.3 +
        openness_gap * 0.3 +
        agreeableness_gap * 0.2 +
        conscientiousness_gap * 0.2
    )
    
    return max(0.1, 1.0 - total_gap)


# =============================================================
# 結構性上限
# =============================================================

def compute_ceilings(char: Profile, player: Profile) -> Dict[str, float]:
    """計算關係三維的結構性上限"""
    intimacy_ceiling = 1.0
    intimacy_ceiling -= char.attachment.avoidance * 0.4
    intimacy_ceiling -= (1 - char.personality.openness) * 0.2
    if player.attachment.avoidance > 0.6:
        intimacy_ceiling -= 0.15
    intimacy_ceiling = max(0.2, intimacy_ceiling)
    
    passion_ceiling = 1.0
    passion_ceiling -= abs(char.personality.extraversion - player.personality.extraversion) * 0.3
    if char.personality.neuroticism > 0.6:
        passion_ceiling -= char.attachment.anxiety * 0.2
    passion_ceiling -= char.attachment.avoidance * 0.3
    passion_ceiling = max(0.15, passion_ceiling)
    
    commitment_ceiling = 1.0
    commitment_ceiling -= char.attachment.avoidance * 0.3
    if char.personality.conscientiousness > 0.7 and player.attachment.avoidance > 0.5:
        commitment_ceiling -= 0.2  # 高盡責 × 迴避玩家 = 她不會相信你
    commitment_ceiling = max(0.15, commitment_ceiling)
    
    return {
        'intimacy_ceiling': intimacy_ceiling,
        'passion_ceiling': passion_ceiling,
        'commitment_ceiling': commitment_ceiling,
    }


# =============================================================
# 各吸引子的深度函數
# =============================================================

def depth_consummate(char: Profile, player: Profile) -> float:
    """完美之愛:需要高度相容性"""
    attach_compat = compute_attachment_compatibility(char.attachment, player.attachment)
    pers_compat = compute_personality_compatibility(char.personality, player.personality)
    ceilings = compute_ceilings(char, player)
    ceiling_avg = np.mean(list(ceilings.values()))
    
    overall = attach_compat * 0.4 + pers_compat * 0.3 + ceiling_avg * 0.3
    return overall  # 0-1


def depth_companionate(char: Profile, player: Profile) -> float:
    """友伴之愛:Intimacy+Commitment 高即可,Passion 可以不高"""
    # 只要不是相容性災難就可以
    attach_compat = compute_attachment_compatibility(char.attachment, player.attachment)
    # 高開放性和高親和性有加成
    openness_bonus = (char.personality.openness + player.personality.openness) / 2 * 0.2
    
    base = 0.3 + attach_compat * 0.5 + openness_bonus
    return min(1.0, base)


def depth_mutual_ending(char: Profile, player: Profile) -> float:
    """合意結束:中等相容性但能量不足"""
    # 兩人都是盡責性高、但激情無法產生時
    # 兩人的 extraversion 差異大 → 能量維持困難
    ext_diff = abs(char.personality.extraversion - player.personality.extraversion)
    
    base = 0.3 + ext_diff * 0.4
    
    # 如果是兩個安全型但沒火花
    if (char.attachment.anxiety < 0.4 and char.attachment.avoidance < 0.4 and
        player.attachment.anxiety < 0.4 and player.attachment.avoidance < 0.4):
        if char.personality.neuroticism < 0.3 and player.personality.neuroticism < 0.3:
            base += 0.2  # 太平淡反而容易這樣結束
    
    return min(1.0, base)


def depth_anxious_avoidant_rupture(char: Profile, player: Profile) -> float:
    """依附陷阱:焦慮×迴避"""
    # 核心觸發:一方焦慮且另一方迴避
    trap_strength_1 = char.attachment.avoidance * player.attachment.anxiety
    trap_strength_2 = char.attachment.anxiety * player.attachment.avoidance
    trap_max = max(trap_strength_1, trap_strength_2)
    
    # 非線性:兩個值都高才會真的深
    trap_activated = trap_max ** 1.5
    
    # 如果其中一方是安全型,陷阱消失
    char_secure = (char.attachment.anxiety < 0.3 and char.attachment.avoidance < 0.3)
    player_secure = (player.attachment.anxiety < 0.3 and player.attachment.avoidance < 0.3)
    
    if char_secure or player_secure:
        return 0.1
    
    return min(1.0, 0.3 + trap_activated * 1.5)


def depth_incompatibility(char: Profile, player: Profile) -> float:
    """頻率不對:人格相容性過低"""
    pers_compat = compute_personality_compatibility(char.personality, player.personality)
    
    # 相容性越低,這個吸引子越深
    if pers_compat > 0.6:
        return 0.15  # 其實挺合的,不會收束到這
    
    # 雙方都是迴避型也容易到這
    both_avoidant = (char.attachment.avoidance > 0.5 and player.attachment.avoidance > 0.5)
    avoidant_bonus = 0.3 if both_avoidant else 0
    
    return min(1.0, (1 - pers_compat) * 1.2 + avoidant_bonus)


def depth_liberation(char: Profile, player: Profile) -> float:
    """救贖式離開:玩家要夠安全來啟動角色成長"""
    # 玩家要是安全型(才能給空間)
    player_secure_score = (1 - player.attachment.anxiety) * (1 - player.attachment.avoidance)
    
    # 角色要是迴避型但有成長潛力(openness 不能太低)
    char_has_wound = char.attachment.avoidance > 0.5
    char_can_grow = char.personality.openness > 0.4
    
    if not char_has_wound:
        return 0.2  # 角色沒傷,不需要被救
    if not char_can_grow:
        return 0.15  # 角色封閉,救不了
    if player_secure_score < 0.3:
        return 0.25  # 玩家無法提供空間
    
    return min(1.0, 0.4 + player_secure_score * 0.5)


# =============================================================
# 吸引子實例化
# =============================================================

ATTRACTORS = [
    Attractor(
        id='consummate',
        name_zh='完美之愛',
        center=np.array([0.85, 0.70, 0.75]),
        basin_radius=0.12,
        base_depth=0.9,
        depth_function=depth_consummate,
        required_velocity='ascending',
        drama_signature='兩個克制的人終於願意明天見'
    ),
    Attractor(
        id='companionate',
        name_zh='友伴之愛',
        center=np.array([0.75, 0.35, 0.65]),
        basin_radius=0.20,
        base_depth=0.75,
        depth_function=depth_companionate,
        required_velocity='ascending',
        drama_signature='不急著命名的關係'
    ),
    Attractor(
        id='mutual_ending',
        name_zh='合意結束',
        center=np.array([0.55, 0.35, 0.30]),
        basin_radius=0.18,
        base_depth=0.5,
        depth_function=depth_mutual_ending,
        required_velocity='stagnant',
        drama_signature='我們試了,謝謝你,再見'
    ),
    Attractor(
        id='rupture',
        name_zh='依附陷阱決裂',
        center=np.array([0.40, 0.50, 0.20]),
        basin_radius=0.15,
        base_depth=0.6,
        depth_function=depth_anxious_avoidant_rupture,
        required_velocity='oscillating',
        drama_signature='我沒辦法一直被觀察'
    ),
    Attractor(
        id='incompatibility',
        name_zh='頻率不對',
        center=np.array([0.30, 0.25, 0.35]),
        basin_radius=0.20,
        base_depth=0.4,
        depth_function=depth_incompatibility,
        required_velocity='stagnant',
        drama_signature='你是好人,但我們不是一個世界的人'
    ),
    Attractor(
        id='liberation',
        name_zh='救贖式離開',
        center=np.array([0.70, 0.40, 0.55]),
        basin_radius=0.13,
        base_depth=0.65,
        depth_function=depth_liberation,
        required_velocity='descending',
        drama_signature='你讓我想起我還可以走'
    ),
]


# =============================================================
# 地形函數
# =============================================================

def compute_terrain(position: np.ndarray, char: Profile, player: Profile) -> float:
    """
    計算某個位置的地形位能
    所有吸引子的高斯凹陷疊加
    """
    total = 0.0
    for attractor in ATTRACTORS:
        depth = attractor.compute_depth(char, player)
        distance_sq = np.sum((position - attractor.center) ** 2)
        contribution = -depth * np.exp(-distance_sq / (2 * attractor.basin_radius ** 2))
        total += contribution
    return total


# =============================================================
# 主要報告函數
# =============================================================

def generate_terrain_report(
    character: Profile,
    player: Profile,
    c_slice: float = 0.5,
    save_path: str = '/home/claude/terrain_report.png',
    show: bool = False
):
    """
    產生完整的地形報告圖
    
    包含四個子圖:
    1. I-P 切片地形(固定 C)
    2. I-C 切片地形(固定 P)
    3. 吸引子深度條狀圖
    4. 結構性上限與相容性摘要
    """
    fig = plt.figure(figsize=(16, 11))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1], hspace=0.3, wspace=0.3)
    
    # ------ 子圖 1:I-P 切片 ------
    ax1 = fig.add_subplot(gs[0, 0])
    resolution = 60
    I = np.linspace(0, 1, resolution)
    P = np.linspace(0, 1, resolution)
    II, PP = np.meshgrid(I, P)
    TT = np.zeros_like(II)
    for i in range(resolution):
        for j in range(resolution):
            pos = np.array([II[i,j], PP[i,j], c_slice])
            TT[i,j] = compute_terrain(pos, character, player)
    
    cs = ax1.contourf(II, PP, TT, levels=20, cmap='RdYlBu_r')
    ax1.contour(II, PP, TT, levels=10, colors='black', linewidths=0.3, alpha=0.3)
    fig.colorbar(cs, ax=ax1, fraction=0.05)
    
    # 標記吸引子
    for attractor in ATTRACTORS:
        depth = attractor.compute_depth(character, player)
        if depth < 0.2:
            continue
        cx, cy = attractor.center[0], attractor.center[1]
        size = 60 + depth * 200
        ax1.scatter(cx, cy, s=size, c='red', edgecolor='white', linewidth=2, zorder=5)
        ax1.annotate(f"{attractor.id}\n{depth:.2f}",
                    (cx, cy), xytext=(5, 5), textcoords='offset points',
                    fontsize=7, color='white',
                    bbox=dict(boxstyle='round,pad=0.2', facecolor='black', alpha=0.7))
    
    ax1.set_xlabel('Intimacy')
    ax1.set_ylabel('Passion')
    ax1.set_title(f'I-P slice (Commitment = {c_slice:.1f})')
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 1)
    ax1.set_aspect('equal')
    
    # ------ 子圖 2:I-C 切片(固定 P=0.5)------
    ax2 = fig.add_subplot(gs[0, 1])
    p_slice = 0.5
    I2 = np.linspace(0, 1, resolution)
    C2 = np.linspace(0, 1, resolution)
    II2, CC2 = np.meshgrid(I2, C2)
    TT2 = np.zeros_like(II2)
    for i in range(resolution):
        for j in range(resolution):
            pos = np.array([II2[i,j], p_slice, CC2[i,j]])
            TT2[i,j] = compute_terrain(pos, character, player)
    
    cs2 = ax2.contourf(II2, CC2, TT2, levels=20, cmap='RdYlBu_r')
    ax2.contour(II2, CC2, TT2, levels=10, colors='black', linewidths=0.3, alpha=0.3)
    fig.colorbar(cs2, ax=ax2, fraction=0.05)
    
    for attractor in ATTRACTORS:
        depth = attractor.compute_depth(character, player)
        if depth < 0.2:
            continue
        cx, cy = attractor.center[0], attractor.center[2]
        size = 60 + depth * 200
        ax2.scatter(cx, cy, s=size, c='red', edgecolor='white', linewidth=2, zorder=5)
        ax2.annotate(f"{attractor.id}", (cx, cy),
                    xytext=(5, 5), textcoords='offset points',
                    fontsize=7, color='white',
                    bbox=dict(boxstyle='round,pad=0.2', facecolor='black', alpha=0.7))
    
    ax2.set_xlabel('Intimacy')
    ax2.set_ylabel('Commitment')
    ax2.set_title(f'I-C slice (Passion = {p_slice:.1f})')
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.set_aspect('equal')
    
    # ------ 子圖 3:吸引子深度條狀圖 ------
    ax3 = fig.add_subplot(gs[1, 0])
    names = [a.id for a in ATTRACTORS]
    depths = [a.compute_depth(character, player) for a in ATTRACTORS]
    colors = []
    for d in depths:
        if d > 0.7:
            colors.append('#c0392b')  # 深紅
        elif d > 0.5:
            colors.append('#e67e22')  # 橘
        elif d > 0.3:
            colors.append('#f39c12')  # 黃
        else:
            colors.append('#bdc3c7')  # 灰
    
    bars = ax3.barh(names, depths, color=colors, edgecolor='black', linewidth=0.5)
    ax3.set_xlim(0, 1)
    ax3.set_xlabel('Depth (attractor strength)')
    ax3.set_title('Attractor depths for this pairing')
    ax3.grid(axis='x', alpha=0.3)
    
    # 在每個 bar 末端標上數值
    for bar, depth in zip(bars, depths):
        ax3.text(depth + 0.02, bar.get_y() + bar.get_height()/2,
                f'{depth:.2f}', va='center', fontsize=9)
    
    # ------ 子圖 4:文字摘要 ------
    ax4 = fig.add_subplot(gs[1, 1])
    ax4.axis('off')
    
    ceilings = compute_ceilings(character, player)
    attach_compat = compute_attachment_compatibility(
        character.attachment, player.attachment
    )
    pers_compat = compute_personality_compatibility(
        character.personality, player.personality
    )
    
    # 找出最深的吸引子
    depths_with_names = list(zip(names, depths))
    depths_with_names.sort(key=lambda x: x[1], reverse=True)
    top_three = depths_with_names[:3]
    
    summary_text = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TERRAIN ANALYSIS REPORT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CHARACTER: {character.name}
  Big Five: N={character.personality.neuroticism:.2f}
            E={character.personality.extraversion:.2f}
            O={character.personality.openness:.2f}
            A={character.personality.agreeableness:.2f}
            C={character.personality.conscientiousness:.2f}
  Attachment: {character.attachment.style_label}
    Anxiety={character.attachment.anxiety:.2f}
    Avoidance={character.attachment.avoidance:.2f}

PLAYER: {player.name}
  Big Five: N={player.personality.neuroticism:.2f}
            E={player.personality.extraversion:.2f}
            O={player.personality.openness:.2f}
            A={player.personality.agreeableness:.2f}
            C={player.personality.conscientiousness:.2f}
  Attachment: {player.attachment.style_label}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
COMPATIBILITY SCORES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Attachment compatibility: {attach_compat:.2f}
  Personality compatibility: {pers_compat:.2f}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STRUCTURAL CEILINGS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Intimacy ceiling:   {ceilings['intimacy_ceiling']:.2f}
  Passion ceiling:    {ceilings['passion_ceiling']:.2f}
  Commitment ceiling: {ceilings['commitment_ceiling']:.2f}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TOP 3 LIKELY ENDINGS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    for i, (name, depth) in enumerate(top_three, 1):
        attractor = next(a for a in ATTRACTORS if a.id == name)
        summary_text += f"  {i}. {attractor.name_zh} ({name}): {depth:.2f}\n"
        summary_text += f"     \"{attractor.drama_signature}\"\n"
    
    ax4.text(0.02, 0.98, summary_text, transform=ax4.transAxes,
            fontsize=8.5,
            fontfamily='Noto Sans CJK JP',
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='#f5f5f5',
                     edgecolor='#333', linewidth=1.5))
    
    # 整體標題
    fig.suptitle(
        f'Terrain Report: {character.name} × {player.name}',
        fontsize=15, y=0.995, fontweight='bold'
    )
    
    plt.savefig(save_path, dpi=130, bbox_inches='tight')
    if show:
        plt.show()
    else:
        plt.close()
    
    return {
        'top_endings': top_three,
        'ceilings': ceilings,
        'attachment_compatibility': attach_compat,
        'personality_compatibility': pers_compat,
    }


# =============================================================
# 預設角色庫(可以直接拿來測試)
# =============================================================

def xiaoyu() -> Profile:
    """小雨 - 恐懼迴避型"""
    return Profile(
        name='小雨',
        personality=BigFive(
            neuroticism=0.7,
            extraversion=0.3,
            openness=0.6,
            agreeableness=0.5,
            conscientiousness=0.8
        ),
        attachment=Attachment(anxiety=0.65, avoidance=0.75)
    )


def player_anxious() -> Profile:
    """焦慮型玩家"""
    return Profile(
        name='Anxious Player',
        personality=BigFive(
            neuroticism=0.7,
            extraversion=0.6,
            openness=0.6,
            agreeableness=0.7,
            conscientiousness=0.5
        ),
        attachment=Attachment(anxiety=0.75, avoidance=0.25)
    )


def player_secure() -> Profile:
    """安全型玩家"""
    return Profile(
        name='Secure Player',
        personality=BigFive(
            neuroticism=0.3,
            extraversion=0.55,
            openness=0.6,
            agreeableness=0.7,
            conscientiousness=0.7
        ),
        attachment=Attachment(anxiety=0.25, avoidance=0.25)
    )


def player_avoidant() -> Profile:
    """迴避型玩家"""
    return Profile(
        name='Avoidant Player',
        personality=BigFive(
            neuroticism=0.4,
            extraversion=0.3,
            openness=0.5,
            agreeableness=0.4,
            conscientiousness=0.6
        ),
        attachment=Attachment(anxiety=0.25, avoidance=0.8)
    )


# 額外的對照角色,讓你看非小雨的可能性

def meigo() -> Profile:
    """Meigo - 安全型角色"""
    return Profile(
        name='Meigo',
        personality=BigFive(
            neuroticism=0.3,
            extraversion=0.7,
            openness=0.7,
            agreeableness=0.75,
            conscientiousness=0.6
        ),
        attachment=Attachment(anxiety=0.25, avoidance=0.20)
    )


def zhenli() -> Profile:
    """真理子 - 焦慮專注型"""
    return Profile(
        name='真理子',
        personality=BigFive(
            neuroticism=0.75,
            extraversion=0.6,
            openness=0.6,
            agreeableness=0.6,
            conscientiousness=0.5
        ),
        attachment=Attachment(anxiety=0.80, avoidance=0.25)
    )


# =============================================================
# 命令列 Demo
# =============================================================

def main():
    """執行完整的 demo:跑四組對比,產出四張報告"""
    
    print("\n" + "="*60)
    print("Terrain Design Tool — Demo")
    print("="*60 + "\n")
    
    # 四組對比
    pairings = [
        (xiaoyu(), player_anxious(), '/home/claude/report_xiaoyu_anxious.png',
         '小雨 × 焦慮玩家 (陷阱預警)'),
        (xiaoyu(), player_secure(), '/home/claude/report_xiaoyu_secure.png',
         '小雨 × 安全玩家 (療癒組合)'),
        (xiaoyu(), player_avoidant(), '/home/claude/report_xiaoyu_avoidant.png',
         '小雨 × 迴避玩家 (平行線)'),
        (meigo(), player_anxious(), '/home/claude/report_meigo_anxious.png',
         'Meigo × 焦慮玩家 (安全型能穩定焦慮嗎?)'),
    ]
    
    results = {}
    for char, player, path, label in pairings:
        print(f"\n▶ Generating: {label}")
        print("-" * 60)
        
        analysis = generate_terrain_report(char, player, save_path=path)
        
        print(f"  Top 3 endings:")
        for i, (name, depth) in enumerate(analysis['top_endings'], 1):
            print(f"    {i}. {name}: {depth:.2f}")
        
        print(f"  Attachment compat: {analysis['attachment_compatibility']:.2f}")
        print(f"  Personality compat: {analysis['personality_compatibility']:.2f}")
        print(f"  Ceilings: I={analysis['ceilings']['intimacy_ceiling']:.2f} "
              f"P={analysis['ceilings']['passion_ceiling']:.2f} "
              f"C={analysis['ceilings']['commitment_ceiling']:.2f}")
        print(f"  Saved: {path}")
        
        results[label] = analysis
    
    print("\n" + "="*60)
    print("Demo complete. Four reports generated.")
    print("="*60)
    
    return results


if __name__ == '__main__':
    main()

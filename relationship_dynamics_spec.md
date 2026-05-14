# 關係動力系統:吸引子與地形的數學定義

> **文件性質:** 技術核心規格 — 統一吸引子框架的數學基礎
> **版本:** v1.0
> **日期:** 2026-04-21
> **前置閱讀:** project_overview.md, core_thesis_v2.md
> **本文目的:** 建立完整的關係動力系統數學模型,作為 Phase 0A 實作藍圖

---

## 0. 閱讀指引

這份文件偏技術,但你不需要數學博士才能讀。我用三個層次呈現:

- **白話解釋** — 直覺上在做什麼
- **數學定義** — 精確的公式
- **程式實作** — 可以直接動的 Python code

你可以只讀白話層,或配著數學層讀,或直接看 code。三層講的是同一件事。

---

## 1. 核心觀念:關係作為動力系統

### 1.1 白話

想像兩個人的關係是一顆在山谷地形上滾動的球。

- **球的位置** = 關係的現狀(Intimacy、Passion、Commitment 的當前值)
- **球的速度** = 關係的走向(最近幾輪在往哪個方向移動)
- **地形** = 兩個人的兼容性(人格、依附風格的組合形成的地形)
- **山谷** = 吸引子(關係會自然收束到的結局)
- **每輪對話** = 對球施加一個小推力

結局不是在某一輪觸發的,而是球最終滾進了哪個山谷。

### 1.2 數學

關係狀態是 3 維空間的一個點:

$$\mathbf{r}(t) = (I(t), P(t), C(t)) \in [0, 1]^3$$

其中:
- $I(t)$ = Intimacy at turn $t$
- $P(t)$ = Passion at turn $t$  
- $C(t)$ = Commitment at turn $t$

這個點隨時間演化,演化由下列方程決定:

$$\frac{d\mathbf{r}}{dt} = \mathbf{F}(\mathbf{r}, \mathbf{c}, \mathbf{p}, u)$$

其中:
- $\mathbf{c}$ = 角色的人格向量(Big Five + Attachment)
- $\mathbf{p}$ = 玩家的估算人格向量
- $u$ = 玩家當前輪次的輸入(語音轉文字 + 聲學特徵)
- $\mathbf{F}$ = 動力函數(下面詳細定義)

### 1.3 為什麼這樣設計

傳統戀愛遊戲的關係演化是:

```
好感度(t+1) = 好感度(t) + 本輪delta
```

這是**一階線性系統**,沒有地形、沒有慣性、沒有吸引子。

我們的系統是:

```
關係向量(t+1) = 關係向量(t) + F(關係向量, 角色, 玩家, 輸入)
```

這是**多維非線性動力系統**,有慣性(速度)、有地形(相容性)、有吸引子(結局)。這才能產生真實關係的複雜性。

---

## 2. 地形函數(Terrain Function)

地形是整個系統的核心創新。地形決定了:哪些結局對這個角色+玩家組合而言是「吸引力大的」,哪些是「吸引力小的」。

### 2.1 白話

同一個角色面對不同玩家,地形完全不同。

對小雨(恐懼迴避型)而言:
- 如果玩家也是焦慮型 → **Anxious-Avoidant Rupture 的山谷非常深**,球容易滾進去
- 如果玩家是安全型 → **Rupture 的谷變淺,Companionate Love 的谷變深**
- 如果玩家是迴避型 → **Two Parallel Lines 的谷變深**,其他谷變淺

地形不是固定的,是角色 × 玩家組合產生的。

### 2.2 地形的數學定義

地形是一個純量場 $T: [0,1]^3 \to \mathbb{R}$,定義在關係向量空間上。

$$T(\mathbf{r}) = \sum_{k=1}^{N} w_k \cdot \exp\left(-\frac{\|\mathbf{r} - \mathbf{a}_k\|^2}{2\sigma_k^2}\right)$$

其中:
- $\mathbf{a}_k$ = 第 k 個吸引子的中心位置
- $\sigma_k$ = 第 k 個吸引子的盆地寬度
- $w_k$ = 第 k 個吸引子的深度(可正可負,這裡用負值表示「向下的谷」)

**直覺:** 地形是所有吸引子的「山谷形狀」疊加起來的結果。每個吸引子是一個高斯型的凹陷,寬度由 $\sigma$ 決定,深度由 $w$ 決定。

### 2.3 角色與玩家如何決定 $w_k$

這是地形系統的關鍵:**每個吸引子的深度 $w_k$ 不是常數,而是角色和玩家屬性的函數。**

$$w_k = w_k^{base} \cdot g_k(\mathbf{c}, \mathbf{p})$$

其中:
- $w_k^{base}$ = 該吸引子的基礎深度(所有角色都共享)
- $g_k(\mathbf{c}, \mathbf{p})$ = 角色和玩家屬性對此吸引子的調節函數

### 2.4 實例:Anxious-Avoidant Rupture 的深度函數

```python
def depth_anxious_avoidant_rupture(character, player_estimated):
    """
    這個吸引子對「焦慮玩家 × 迴避角色」的組合特別深
    """
    base_depth = 0.5
    
    # 焦慮 × 迴避是核心觸發條件
    anxiety_avoidance_product = (
        player_estimated.attachment.anxiety * 
        character.attachment.avoidance
    )
    
    # 如果都高,深度會大幅放大
    # 這是一個非線性函數,只有兩個都高才會觸發
    trigger_strength = anxiety_avoidance_product ** 2
    
    # 如果角色是安全型(低迴避),這個吸引子幾乎消失
    if character.attachment.avoidance < 0.4:
        return 0.1
    
    # 如果玩家是安全型(低焦慮),這個吸引子也變淺
    if player_estimated.attachment.anxiety < 0.3:
        return 0.15
    
    return base_depth + trigger_strength * 1.5
```

### 2.5 實例:Consummate Love 的深度函數

```python
def depth_consummate_love(character, player_estimated):
    """
    完美之愛的深度取決於整體相容性
    """
    base_depth = 0.8  # 基礎很深(所有玩家都在追求)
    
    # 依附相容性
    attachment_compat = compute_attachment_compatibility(
        character.attachment,
        player_estimated.attachment
    )
    
    # 人格相容性
    personality_compat = compute_personality_compatibility(
        character.personality,
        player_estimated.personality
    )
    
    # 結構性上限(from Layer 3)
    ceiling_compat = min(
        character.relationship.ceilings.intimacy_ceiling,
        character.relationship.ceilings.passion_ceiling,
        character.relationship.ceilings.commitment_ceiling
    )
    
    # 三者都高才會深
    overall_compat = (
        attachment_compat * 0.4 +
        personality_compat * 0.3 +
        ceiling_compat * 0.3
    )
    
    return base_depth * overall_compat
```

### 2.6 依附相容性矩陣

```python
def compute_attachment_compatibility(char_att, player_att):
    """
    基於依附研究文獻的兩兩相容性矩陣
    """
    # 距離越近,但不是越像越好
    # 安全型 × 任何型 都 OK
    # 兩個不安全型 × 不安全型 通常災難
    
    char_is_secure = (char_att.anxiety < 0.4 and char_att.avoidance < 0.4)
    player_is_secure = (player_att.anxiety < 0.4 and player_att.avoidance < 0.4)
    
    if char_is_secure and player_is_secure:
        return 0.95  # 最高相容性
    
    if char_is_secure or player_is_secure:
        return 0.75  # 一方安全可以穩定另一方
    
    # 兩個都不安全
    # 焦慮-迴避陷阱最差
    anxiety_avoidance_clash = max(
        char_att.anxiety * player_att.avoidance,
        char_att.avoidance * player_att.anxiety
    )
    
    return 0.5 - anxiety_avoidance_clash * 0.4
```

### 2.7 地形視覺化(開發工具)

為了調校,實作一個地形視覺化工具非常重要。一張圖勝過千言萬語:

```python
def visualize_terrain(character, player_estimated):
    """
    對特定角色+玩家組合,畫出關係空間的地形圖
    因為是 3 維,用 2D 切片呈現(固定 Commitment 在中位)
    """
    import matplotlib.pyplot as plt
    import numpy as np
    
    I = np.linspace(0, 1, 50)
    P = np.linspace(0, 1, 50)
    II, PP = np.meshgrid(I, P)
    
    TT = np.zeros_like(II)
    for i in range(50):
        for j in range(50):
            r = np.array([II[i,j], PP[i,j], 0.5])
            TT[i,j] = compute_terrain(r, character, player_estimated)
    
    plt.contourf(II, PP, TT, levels=20)
    plt.colorbar(label="Terrain potential")
    plt.xlabel("Intimacy")
    plt.ylabel("Passion")
    plt.title(f"Terrain for {character.name} × player profile")
    
    # 標示吸引子位置
    for attractor in all_attractors:
        plt.plot(attractor.center[0], attractor.center[1], 'r*')
        plt.annotate(attractor.id, attractor.center[:2])
```

**用這個工具你可以一眼看出:對某個玩家而言,哪些結局容易到達、哪些基本不可能。** 這是調校遊戲平衡的關鍵。

---

## 3. 動力函數 $\mathbf{F}$

動力函數決定每一輪關係向量怎麼移動。它由三個部分組成:

$$\frac{d\mathbf{r}}{dt} = \mathbf{F}_{\text{input}}(u) + \mathbf{F}_{\text{terrain}}(\mathbf{r}) + \mathbf{F}_{\text{damping}}(\mathbf{v})$$

### 3.1 輸入力(Input Force)$\mathbf{F}_{\text{input}}$

這是玩家發話對關係的直接推動力。由狀態更新 agent 讀取對話後輸出:

```json
{
  "relationship_delta": {
    "intimacy": +0.05,
    "passion": +0.02,
    "commitment": 0.0
  }
}
```

**白話:** 玩家說的話是一個推力,把球往某個方向推一下。

### 3.2 地形力(Terrain Force)$\mathbf{F}_{\text{terrain}}$

這是地形的梯度產生的力,讓球自然往最近的山谷滾。

$$\mathbf{F}_{\text{terrain}}(\mathbf{r}) = -\nabla T(\mathbf{r})$$

其中 $\nabla$ 是梯度算子(對 I, P, C 三個維度的偏微分)。

**白話:** 山谷會吸引球,越接近山谷,吸引力越強。

```python
def terrain_force(position, character, player_estimated, step=0.01):
    """
    計算地形在當前位置產生的力(數值梯度)
    """
    grad = np.zeros(3)
    current_terrain = compute_terrain(position, character, player_estimated)
    
    for i in range(3):
        shifted = position.copy()
        shifted[i] += step
        shifted_terrain = compute_terrain(shifted, character, player_estimated)
        grad[i] = (shifted_terrain - current_terrain) / step
    
    # 負梯度 = 往下坡走的方向
    return -grad
```

**這是吸引子框架的核心魔法。** 沒有人需要寫「當 Intimacy = 0.7 時觸發 Companionate Love」這種規則——地形自動把球吸引過去。

### 3.3 阻尼力(Damping Force)$\mathbf{F}_{\text{damping}}$

這是讓關係有慣性的機制。

$$\mathbf{F}_{\text{damping}}(\mathbf{v}) = -\lambda \cdot \mathbf{v}$$

其中 $\mathbf{v}$ 是當前速度,$\lambda$ 是阻尼係數(建議 0.1-0.3)。

**白話:** 關係不會無限加速,也不會無限減速——阻尼讓系統最終會穩定在某個地方。

---

## 4. 速度與歷史追蹤

### 4.1 速度計算

速度是過去 N 輪的變化平均,但不是簡單平均,而是**指數加權平均**(更近的輪次權重更大):

$$\mathbf{v}(t) = \sum_{i=1}^{N} \alpha^{i-1} \cdot (\mathbf{r}(t-i+1) - \mathbf{r}(t-i))$$

其中 $\alpha$ 是衰減係數(建議 0.8),$N$ 是窗口大小(建議 5)。

```python
def compute_velocity(history, alpha=0.8, window=5):
    """
    指數加權平均的速度
    """
    if len(history) < 2:
        return np.zeros(3)
    
    actual_window = min(window, len(history) - 1)
    velocity = np.zeros(3)
    total_weight = 0
    
    for i in range(actual_window):
        delta = history[-(i+1)] - history[-(i+2)]
        weight = alpha ** i
        velocity += delta * weight
        total_weight += weight
    
    return velocity / total_weight
```

### 4.2 加速度與震盪度

**加速度:** 速度變化的速率

```python
def compute_acceleration(history):
    """正值 = 關係在加速推進;負值 = 在減速"""
    if len(history) < 10:
        return "unknown"
    
    recent_v = compute_velocity(history[-5:])
    older_v = compute_velocity(history[-10:-5])
    
    diff = np.linalg.norm(recent_v) - np.linalg.norm(older_v)
    if diff > 0.02: return "accelerating"
    if diff < -0.02: return "decelerating"
    return "steady"
```

**震盪度:** 方向反轉的頻率(依附陷阱的數學表達)

```python
def compute_oscillation(history):
    """
    震盪度:軌跡來回擺動的程度
    高震盪 = 依附-迴避陷阱的特徵
    """
    if len(history) < 6:
        return 0
    
    direction_flips = 0
    for dim in range(3):
        trajectory = [h[dim] for h in history[-6:]]
        for i in range(1, len(trajectory) - 1):
            prev_diff = trajectory[i] - trajectory[i-1]
            next_diff = trajectory[i+1] - trajectory[i]
            if prev_diff * next_diff < 0:  # 方向反轉
                direction_flips += 1
    
    return direction_flips / 15  # 正規化到 0-1
```

### 4.3 完整的關係向量類別

```python
from dataclasses import dataclass, field
from typing import List
import numpy as np

@dataclass
class RelationshipVector:
    # 當前位置
    position: np.ndarray = field(default_factory=lambda: np.zeros(3))
    
    # 歷史快照(每輪存一次)
    history: List[np.ndarray] = field(default_factory=list)
    
    # 吸引子到達歷史(用於判定是否已接近某個吸引子)
    attractor_proximity_history: dict = field(default_factory=dict)
    
    def update(self, delta, terrain_force=None, damping_coef=0.15):
        """每輪更新位置"""
        # 記錄當前位置到歷史
        self.history.append(self.position.copy())
        if len(self.history) > 20:
            self.history.pop(0)
        
        # 應用外力(delta)
        new_velocity = self.velocity + delta
        
        # 應用地形力
        if terrain_force is not None:
            new_velocity += terrain_force * 0.05  # 小係數,避免地形主導
        
        # 應用阻尼
        new_velocity *= (1 - damping_coef)
        
        # 更新位置
        self.position = np.clip(self.position + new_velocity, 0, 1)
    
    @property
    def velocity(self):
        return compute_velocity(self.history + [self.position])
    
    @property
    def acceleration(self):
        return compute_acceleration(self.history + [self.position])
    
    @property
    def oscillation(self):
        return compute_oscillation(self.history + [self.position])
    
    def distance_to(self, attractor_center):
        """到某個吸引子中心的歐氏距離"""
        return np.linalg.norm(self.position - np.array(attractor_center))
```

---

## 5. 吸引子的完整定義

### 5.1 吸引子結構

```python
@dataclass
class Attractor:
    id: str
    
    # 中心位置
    center: np.ndarray  # shape (3,): [I, P, C]
    
    # 盆地半徑(高斯的 sigma)
    basin_radius: float  # 建議範圍 0.1 - 0.3
    
    # 基礎深度
    base_depth: float  # 建議範圍 0.3 - 1.0
    
    # 深度計算函數(接收 character, player,回傳實際深度)
    depth_function: callable
    
    # 軌跡需求
    required_velocity_direction: str  # "ascending", "descending", "stagnant", "oscillating", "any"
    min_velocity_magnitude: float = 0.0
    
    # 特殊條件(純邏輯判斷)
    special_conditions: List[str] = field(default_factory=list)
    
    # 戲劇資產
    drama_signature: str = ""
    scene_template: str = ""  # 結局場景文字範本
    analysis_template: str = ""  # 結局分析文字範本
    
    def compute_actual_depth(self, character, player_estimated):
        """動態計算此吸引子在當前角色+玩家下的深度"""
        return self.depth_function(character, player_estimated) * self.base_depth
    
    def velocity_compatible(self, current_velocity):
        """當前軌跡是否符合此吸引子的需求"""
        magnitude = np.linalg.norm(current_velocity)
        
        if magnitude < self.min_velocity_magnitude:
            return False
        
        if self.required_velocity_direction == "any":
            return True
        
        # 總和方向:所有維度的總變化
        total_change = np.sum(current_velocity)
        
        if self.required_velocity_direction == "ascending":
            return total_change > 0.01
        elif self.required_velocity_direction == "descending":
            return total_change < -0.01
        elif self.required_velocity_direction == "stagnant":
            return abs(total_change) < 0.01
        elif self.required_velocity_direction == "oscillating":
            # 這個需要檢查震盪度,不只是方向
            return True  # 另外判斷
        
        return False
```

### 5.2 Phase 0A 的六個吸引子定義

```python
# 1. Consummate Love
consummate = Attractor(
    id="consummate_love",
    center=np.array([0.85, 0.7, 0.75]),
    basin_radius=0.12,
    base_depth=0.9,
    depth_function=depth_consummate_love,
    required_velocity_direction="ascending",
    min_velocity_magnitude=0.02,
    special_conditions=["turn_count >= 20", "at_least_one_secret_revealed"],
    drama_signature="兩個克制的人終於願意明天見"
)

# 2. Companionate Love (小雨最自然的吸引子)
companionate = Attractor(
    id="companionate_love",
    center=np.array([0.75, 0.35, 0.65]),
    basin_radius=0.2,
    base_depth=0.75,
    depth_function=depth_companionate_love,
    required_velocity_direction="ascending",
    min_velocity_magnitude=0.01,
    special_conditions=["turn_count >= 18"],
    drama_signature="不急著命名的關係"
)

# 3. Mutual Ending
mutual = Attractor(
    id="mutual_ending",
    center=np.array([0.55, 0.35, 0.3]),
    basin_radius=0.18,
    base_depth=0.5,
    depth_function=depth_mutual_ending,
    required_velocity_direction="stagnant",
    special_conditions=["turn_count >= 15"],
    drama_signature="我們試了,謝謝你,再見"
)

# 4. Anxious-Avoidant Rupture
rupture = Attractor(
    id="anxious_avoidant_rupture",
    center=np.array([0.4, 0.5, 0.2]),
    basin_radius=0.15,
    base_depth=0.6,
    depth_function=depth_anxious_avoidant_rupture,
    required_velocity_direction="oscillating",
    special_conditions=["oscillation_score >= 0.3"],
    drama_signature="我沒辦法一直被觀察"
)

# 5. Incompatibility
incompat = Attractor(
    id="incompatibility",
    center=np.array([0.3, 0.25, 0.35]),
    basin_radius=0.2,
    base_depth=0.4,
    depth_function=depth_incompatibility,
    required_velocity_direction="stagnant",
    special_conditions=[
        "turn_count >= 12",
        "personality_compatibility < 0.4"
    ],
    drama_signature="你是好人,但我們不是一個世界的人"
)

# 6. Liberation (最特別的吸引子)
liberation = Attractor(
    id="liberation",
    center=np.array([0.7, 0.4, 0.55]),
    basin_radius=0.13,
    base_depth=0.65,
    depth_function=depth_liberation,
    required_velocity_direction="descending",  # 注意是下降軌跡!
    special_conditions=[
        "intimacy_peaked_and_descended",
        "character_avoidance_decreased_in_session"
    ],
    drama_signature="你讓我想起我還可以走"
)

ALL_ATTRACTORS = [
    consummate, companionate, mutual,
    rupture, incompat, liberation
]
```

### 5.3 Liberation 吸引子的特殊性

Liberation 是整個系統中**最能展示動態軌跡重要性**的吸引子。它的觸發條件不是「當前位置」,而是「軌跡形狀」:

```python
def check_liberation_trajectory(history):
    """
    Liberation 需要一個特殊的軌跡形狀:
    先攀升到高點,然後主動下降
    """
    if len(history) < 10:
        return False
    
    intimacy_trajectory = [h[0] for h in history]
    
    # 找出 intimacy 的最高點
    peak_idx = np.argmax(intimacy_trajectory)
    peak_value = intimacy_trajectory[peak_idx]
    
    # 條件 1:峰值必須夠高
    if peak_value < 0.7:
        return False
    
    # 條件 2:峰值必須在遊戲中段,不是最後
    if peak_idx > len(history) - 3:
        return False
    
    # 條件 3:峰值之後有明顯下降
    post_peak = intimacy_trajectory[peak_idx:]
    if post_peak[-1] > peak_value - 0.1:
        return False
    
    # 條件 4:下降不是因為 rupture(震盪)而是平順的
    post_peak_oscillation = compute_oscillation_subset(post_peak)
    if post_peak_oscillation > 0.2:
        return False
    
    return True
```

**這個吸引子在傳統系統裡完全不可能表達**——因為它需要知道「軌跡的完整形狀」,而不只是「當前位置」。

---

## 6. 結局判定演算法

### 6.1 完整流程

```python
def determine_ending(
    relationship_vector: RelationshipVector,
    character,
    player_estimated,
    world_state
):
    """
    在遊戲結束條件滿足時呼叫,決定走向哪個結局
    """
    candidates = []
    
    for attractor in ALL_ATTRACTORS:
        # 步驟 1:檢查特殊條件
        if not check_special_conditions(attractor, world_state, relationship_vector):
            continue
        
        # 步驟 2:檢查軌跡兼容性
        if not attractor.velocity_compatible(relationship_vector.velocity):
            continue
        
        # 步驟 3:計算此吸引子在當前組合下的深度
        actual_depth = attractor.compute_actual_depth(character, player_estimated)
        
        # 步驟 4:計算到中心的距離
        distance = relationship_vector.distance_to(attractor.center)
        
        # 步驟 5:計算「吸引力分數」
        # 深度越深、距離越近、軌跡越對,分數越高
        pull_strength = actual_depth * np.exp(
            -distance**2 / (2 * attractor.basin_radius**2)
        )
        
        # 步驟 6:加上軌跡匹配獎勵
        velocity_match = compute_velocity_match_score(
            relationship_vector.velocity,
            attractor.required_velocity_direction
        )
        
        final_score = pull_strength * (0.5 + 0.5 * velocity_match)
        
        candidates.append({
            "attractor": attractor,
            "score": final_score,
            "distance": distance,
            "depth": actual_depth
        })
    
    if not candidates:
        return get_default_ending()  # 保底
    
    # 選分數最高的
    candidates.sort(key=lambda x: x["score"], reverse=True)
    winner = candidates[0]["attractor"]
    
    # 記錄判定過程(供 debug 和結局分析畫面使用)
    log_ending_determination(candidates, relationship_vector)
    
    return winner
```

### 6.2 結局觸發時機

不是每輪都判定結局。觸發點包括:

```python
def should_trigger_ending(world_state, relationship_vector):
    """判斷是否到了該收束結局的時刻"""
    
    # 硬性上限
    if world_state.turn_count >= MAX_TURNS:
        return True
    
    # 角色主動結束
    if character.mood.withdrawal_intent > 0.85:
        return True
    
    # 向量進入某吸引子盆地中心
    for attractor in ALL_ATTRACTORS:
        distance = relationship_vector.distance_to(attractor.center)
        if distance < attractor.basin_radius * 0.3:  # 非常接近中心
            if world_state.turn_count >= attractor.min_turn_count:
                return True
    
    # 速度接近零(動力耗盡)
    if np.linalg.norm(relationship_vector.velocity) < 0.005:
        if world_state.turn_count >= 15:
            return True
    
    # Liberation 特殊觸發:軌跡形狀達成
    if check_liberation_trajectory(relationship_vector.history):
        return True
    
    return False
```

### 6.3 為什麼這個演算法符合直覺

舉個具體例子,假設遊戲玩到第 20 輪時:

- **當前位置:** I=0.6, P=0.3, C=0.5
- **速度:** 下降中
- **角色:** 小雨(恐懼迴避型)
- **玩家:** 估算為焦慮型

各吸引子的分數可能是:

| 吸引子 | 距離 | 深度 | 軌跡符合 | 分數 |
|--------|-----|------|---------|------|
| Consummate | 0.42 | 0.3(低,因不相容) | 否(非上升) | 很低 |
| Companionate | 0.23 | 0.6 | 否 | 中 |
| Mutual Ending | 0.26 | 0.5 | 否(速度不是停滯) | 中 |
| Rupture | 0.35 | 0.85(高) | 需要震盪 | 看震盪度 |
| Incompatibility | 0.40 | 0.3 | 否 | 低 |
| Liberation | 0.18 | 0.7 | **是(下降)** | **最高** |

所以這個案例會走向 **Liberation**——即使球不在 Consummate Love 附近,下降的軌跡 + Liberation 吸引子的深度,讓這個結局自然浮現。

**這就是統一框架的美**:沒有人寫「如果 X Y Z 就觸發 Liberation」這種規則,它只是從數學自然浮現。

---

## 7. 狀態更新 Agent 的職責變化

原本狀態 agent 輸出 `relationship_delta`,現在要輸出**更豐富的資訊**,因為它要讓動力系統知道玩家本輪發話的「能量」。

### 7.1 新版狀態 Agent 輸出

```json
{
  "direct_delta": {
    "intimacy": 0.04,
    "passion": 0.01,
    "commitment": 0.02
  },
  
  "input_energy": 0.6,
  
  "attachment_activation": {
    "player_anxiety_triggered": true,
    "character_avoidance_triggered": false
  },
  
  "private_thought_shift": "她發現自己有點開始放鬆了",
  
  "mood_update": { ... },
  
  "new_flags": { ... },
  
  "reasoning": "玩家分享脆弱時刻,但用太肯定的語氣,她的迴避沒被觸發但也沒完全打開"
}
```

新增欄位的用途:
- **input_energy**:這輪玩家發話的「情感強度」,用於速度計算
- **attachment_activation**:標記本輪是否觸發了依附動態(影響震盪度累積)
- **private_thought_shift**:角色內心獨白的演化

### 7.2 Delta 如何轉換成動力

```python
def apply_turn_update(relationship_vector, state_update, character, player_est):
    """單輪完整的動力系統更新"""
    
    # 1. 讀取 LLM 輸出的直接 delta
    direct_delta = np.array([
        state_update["direct_delta"]["intimacy"],
        state_update["direct_delta"]["passion"],
        state_update["direct_delta"]["commitment"]
    ])
    
    # 2. 計算地形力
    terrain_force_vec = terrain_force(
        relationship_vector.position,
        character,
        player_est
    )
    
    # 3. 依附觸發額外推力
    attachment_push = np.zeros(3)
    if state_update["attachment_activation"]["character_avoidance_triggered"]:
        # 迴避觸發會把 Intimacy 和 Commitment 往下推
        attachment_push[0] -= 0.02  # Intimacy
        attachment_push[2] -= 0.02  # Commitment
    
    # 4. 綜合更新
    total_force = (
        direct_delta * 1.0 +        # 主要是 LLM 判斷的 delta
        terrain_force_vec * 0.05 +  # 地形的輕微牽引
        attachment_push * 1.0        # 依附觸發的直接影響
    )
    
    relationship_vector.update(
        delta=total_force,
        damping_coef=0.15
    )
```

---

## 8. 結局分析畫面的動態生成

統一吸引子框架的一大好處:**結局分析可以根據實際軌跡生成**,不用寫死。

### 8.1 分析模板的結構

```python
def generate_ending_analysis(
    winning_attractor,
    relationship_vector,
    character,
    player_estimated,
    all_candidates
):
    """生成結局分析文字"""
    
    analysis = []
    
    # 1. 結局標題
    analysis.append(f"你和{character.name}的故事,走到了這裡。")
    
    # 2. 呈現最終位置
    final_pos = relationship_vector.position
    analysis.append(f"""
    最終關係狀態:
    親密 {visual_bar(final_pos[0])}
    激情 {visual_bar(final_pos[1])}
    承諾 {visual_bar(final_pos[2])}
    """)
    
    # 3. 軌跡描述
    trajectory_shape = describe_trajectory(relationship_vector.history)
    analysis.append(f"你們的軌跡:{trajectory_shape}")
    
    # 4. 為何是這個結局
    analysis.append(explain_why_this_ending(
        winning_attractor,
        character,
        player_estimated,
        all_candidates
    ))
    
    # 5. 依附風格分析(如果相關)
    if winning_attractor.id == "anxious_avoidant_rupture":
        analysis.append(explain_attachment_dynamics(character, player_estimated))
    
    # 6. 其他可能的結局(讓玩家知道重玩可以看到什麼)
    analysis.append(describe_alternatives(all_candidates[:3]))
    
    return "\n\n".join(analysis)


def describe_trajectory(history):
    """把軌跡變成文字描述"""
    if len(history) < 5:
        return "關係才剛開始"
    
    velocity = compute_velocity(history)
    acceleration = compute_acceleration(history)
    oscillation = compute_oscillation(history)
    
    # 主要方向
    if np.sum(velocity) > 0.05:
        direction = "整體是向彼此靠近的"
    elif np.sum(velocity) < -0.05:
        direction = "整體是在遠離的"
    else:
        direction = "整體是停滯的"
    
    # 軌跡形狀
    peak_idx = np.argmax([np.sum(h) for h in history])
    if peak_idx < len(history) - 3 and np.sum(history[-1]) < np.sum(history[peak_idx]) - 0.2:
        shape = "曾經走到過更高的地方,然後回落"
    elif oscillation > 0.3:
        shape = "來回擺盪,沒有穩定的方向"
    else:
        shape = "相對平穩地演進"
    
    return f"{direction},{shape}"


def explain_why_this_ending(winner, char, player, all_candidates):
    """解釋為何是這個結局"""
    # 對比第二名,說明為何這個贏
    runner_up = all_candidates[1] if len(all_candidates) > 1 else None
    
    if winner.id == "liberation":
        return """
        這個結局之所以浮現,是因為你們真的走到了很高的地方——
        但接下來,{char.name} 選擇了讓關係下降。
        不是因為你不好,而是因為她終於準備好面對自己。
        你沒有失去她。你幫助她找回了自己。
        """.format(char=char)
    
    # ... 其他結局的解釋
```

### 8.2 動態分析的力量

因為有軌跡資料,分析可以非常具體:

```
你和小雨的軌跡分析:

第 3 輪 → 第 7 輪:親密度從 0.15 升到 0.42
    這是你們關係最快速的成長期。她開始允許你靠近。

第 8 輪:一個轉折點
    你問她「你在想什麼」,這是你第三次問類似的問題。
    她的迴避啟動(Avoidance: 0.75 → 0.86)。
    從這之後,親密度開始下降。

第 12 輪 → 第 16 輪:來回擺盪
    你試圖靠近 → 她退開 → 你道歉 → 她短暫回應 → 你追問 → 她又退開
    這個模式在依附研究中叫做「protest-withdraw cycle」。

第 17 輪之後:雙方逐漸疲憊
    震盪度下降,但不是因為解決了,而是因為兩人都累了。

結局:Anxious-Avoidant Rupture

這不是你做錯什麼。這是兩個依附風格系統性衝突的結果。
真實世界中,這是關係失敗最常見的模式之一。
```

**這種分析只有在追蹤完整軌跡的系統才能做到。** 傳統好感度系統連自己怎麼變到現在這個數字都不知道。

---

## 9. 實作複雜度評估

### 9.1 比前版增加的工作量

| 項目 | 新增成本 |
|------|---------|
| RelationshipVector 類別 + 歷史追蹤 | 低(1-2 天) |
| 速度、加速度、震盪度計算 | 低(半天) |
| 地形函數 + 角色/玩家調節 | 中(2-3 天) |
| 吸引子定義(6 個) | 中(每個 0.5-1 天) |
| 結局判定演算法 | 低(1 天) |
| 地形視覺化工具 | 低(1 天,但很值得) |
| 動態結局分析生成 | 中(2-3 天) |

**總計:約 2-3 週額外工作量**,合併進原本 Phase 0A 的 6 週計畫。

### 9.2 對現有文件的影響

- **project_overview.md**:需要更新 Section 3(情感維度)和 Section 6(開發路徑)
- **core_thesis_v2.md**:會被 v3 取代
- **phase_0a_starter_pack.md**:技術規格部分需要大改

### 9.3 風險

**新增的主要風險:**

- **平衡調校更困難** — 吸引子深度、地形參數需要大量試玩調整
- **判定過程難以解釋給玩家** — 需要好的視覺化工具
- **可能出現無法預期的結局** — 這其實是 feature,但要確保「無法預期」是合理的,不是 bug

**緩解方式:**
- Phase 0A 先實作 3 個吸引子,跑通再擴充到 6 個
- 地形視覺化工具是必做的開發輔助
- 寫大量的自動化測試,模擬各種玩家行為軌跡

---

## 10. 實作優先順序(修訂 Phase 0A)

基於本文件的技術規格,Phase 0A 的週次計畫調整為:

**Week 0(驗證週)**
- STT + 語音特徵擷取 pipeline
- Gemma 4 E4B 中文穩定度
- 狀態 agent JSON 穩定度

**Week 1-2(基礎架構)**
- RelationshipVector 類別 + 歷史追蹤
- 速度、加速度、震盪度計算
- 地形函數骨架(先用 3 個吸引子)
- 角色載入 + 玩家估算 baseline

**Week 3(動力系統核心)**
- 完整的動力函數 F
- 每輪更新流程整合
- 地形視覺化工具 ⭐(優先做,因為後面調校需要)

**Week 4(吸引子與結局)**
- 3 個吸引子的深度函數
- 結局判定演算法
- 基本結局場景觸發

**Week 5(語音 + 風格推測)**
- 玩家語音特徵擷取整合
- 玩家風格推測 agent
- 動態結局分析生成(簡化版)

**Week 6(測試 + 調校)**
- 自動化軌跡測試(模擬 100 個玩家,看結局分佈合理嗎)
- 手動試玩 10 次
- 朋友試玩 5 人
- 調校地形和吸引子深度

**Week 7(擴充)**
- 加入另外 3 個吸引子(總共 6 個)
- Liberation 吸引子的特殊觸發邏輯
- 結局分析畫面完整版

---

## 11. 驗證標準(更新版 Phase 0A Go/No-Go)

比舊版更嚴格也更有可驗證性:

1. **狀態 agent JSON 穩定度** > 90%(與前同)

2. **軌跡追蹤的正確性** — 模擬 50 組測試對話,驗證速度、加速度、震盪度的計算準確

3. **地形函數的合理性** — 地形視覺化工具生成的圖,對「焦慮玩家 × 迴避角色」組合,Rupture 吸引子應該明顯比 Consummate 更深

4. **結局多樣性** — 模擬 100 個不同玩家 profile,六個吸引子至少出現 4 種(證明不是總是收束到同一個)

5. **Liberation 吸引子能被觸發** — 至少找到一條能走到 Liberation 的玩法(測試軌跡形狀需求是否過嚴)

6. **結局解釋可讀性** — 試玩者讀完結局分析,能否理解「為何是這個結局」(目標 > 70%)

7. **不同玩法的結局差異** — 同一個角色(小雨),不同玩家風格應該產生不同結局(不是所有人都走到 Companionate)

---

## 結語

這份文件建立了關係動力系統的完整數學基礎。核心主張可以濃縮成一句話:

> **關係不是數值,是軌跡;結局不是條件,是吸引子;相容性不是參數,是地形。**

這讓我們不只是「用心理學做戀愛遊戲」,而是**用動力系統科學模擬關係的演化**。愛情結局和分手結局不再是兩套系統,它們是同一個動力系統在不同吸引子收束的結果。

這份文件完成後,core thesis v3 就可以真正寫出來——不再只是漂亮的論述,而是有明確數學基礎的產品宣言。

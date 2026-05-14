"""
關係動力系統視覺化
產生四張圖來說明整個數學模型
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d import Axes3D
import matplotlib as mpl

# 設定字型以支援中文顯示
mpl.rcParams['font.family'] = 'DejaVu Sans'
mpl.rcParams['axes.unicode_minus'] = False

# =============================================================
# 吸引子定義
# =============================================================

ATTRACTORS = {
    'Consummate Love': {
        'center': np.array([0.85, 0.70, 0.75]),
        'radius': 0.12,
    },
    'Companionate Love': {
        'center': np.array([0.75, 0.35, 0.65]),
        'radius': 0.20,
    },
    'Mutual Ending': {
        'center': np.array([0.55, 0.35, 0.30]),
        'radius': 0.18,
    },
    'Anxious-Avoidant\nRupture': {
        'center': np.array([0.40, 0.50, 0.20]),
        'radius': 0.15,
    },
    'Incompatibility': {
        'center': np.array([0.30, 0.25, 0.35]),
        'radius': 0.20,
    },
    'Liberation': {
        'center': np.array([0.70, 0.40, 0.55]),
        'radius': 0.13,
    },
}

# =============================================================
# 地形函數
# =============================================================

def compute_terrain(position, depths):
    """
    計算某個位置的地形「位能」(負值代表凹陷)
    depths: dict of attractor_name -> depth
    """
    total = 0
    for name, attr in ATTRACTORS.items():
        if name not in depths:
            continue
        distance_sq = np.sum((position - attr['center'])**2)
        contribution = -depths[name] * np.exp(
            -distance_sq / (2 * attr['radius']**2)
        )
        total += contribution
    return total


def get_depths_for_scenario(scenario):
    """
    不同的玩家×角色組合產生不同的吸引子深度(地形)
    """
    if scenario == 'anxious_player_avoidant_char':
        # 小雨(恐懼迴避)+ 焦慮型玩家
        return {
            'Consummate Love': 0.25,       # 結構性上限極低
            'Companionate Love': 0.55,     # 中等,但需對的軌跡
            'Mutual Ending': 0.45,
            'Anxious-Avoidant\nRupture': 0.95,  # 極深!典型陷阱
            'Incompatibility': 0.30,
            'Liberation': 0.60,             # 可能的救贖
        }
    elif scenario == 'secure_player_avoidant_char':
        # 小雨 + 安全型玩家
        return {
            'Consummate Love': 0.55,        # 較可能達成
            'Companionate Love': 0.85,      # 最自然的結局
            'Mutual Ending': 0.30,
            'Anxious-Avoidant\nRupture': 0.15,  # 安全型不會觸發
            'Incompatibility': 0.20,
            'Liberation': 0.70,
        }
    elif scenario == 'avoidant_player_avoidant_char':
        # 小雨 + 迴避型玩家
        return {
            'Consummate Love': 0.15,
            'Companionate Love': 0.30,
            'Mutual Ending': 0.75,           # 兩人默契地結束
            'Anxious-Avoidant\nRupture': 0.20,
            'Incompatibility': 0.85,         # 兩條平行線
            'Liberation': 0.25,
        }


# =============================================================
# 圖 1:地形對照 — 三種玩家 × 同一角色
# =============================================================

def plot_terrain_comparison():
    """
    三張地形圖並列,顯示同一個角色面對不同玩家時的地形差異
    為了視覺化,我們固定 Commitment = 0.5,畫 Intimacy × Passion 的切片
    """
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5))
    
    scenarios = [
        ('anxious_player_avoidant_char',
         'Anxious Player × Avoidant Character\n(the classic trap)'),
        ('secure_player_avoidant_char',
         'Secure Player × Avoidant Character\n(the healing match)'),
        ('avoidant_player_avoidant_char',
         'Avoidant Player × Avoidant Character\n(two parallel lines)'),
    ]
    
    # 建立網格
    resolution = 80
    I = np.linspace(0, 1, resolution)
    P = np.linspace(0, 1, resolution)
    II, PP = np.meshgrid(I, P)
    C_slice = 0.5  # 固定 Commitment
    
    for ax, (scenario, title) in zip(axes, scenarios):
        depths = get_depths_for_scenario(scenario)
        
        # 計算地形
        TT = np.zeros_like(II)
        for i in range(resolution):
            for j in range(resolution):
                pos = np.array([II[i,j], PP[i,j], C_slice])
                TT[i,j] = compute_terrain(pos, depths)
        
        # 填色地形(注意 TT 是負值,顏色越深代表谷越深)
        contour = ax.contourf(II, PP, TT, levels=20, cmap='RdYlBu_r')
        ax.contour(II, PP, TT, levels=10, colors='black',
                   linewidths=0.3, alpha=0.3)
        
        # 標記吸引子位置
        for name, attr in ATTRACTORS.items():
            if depths.get(name, 0) < 0.3:
                continue  # 太淺的就不標了
            cx, cy = attr['center'][0], attr['center'][1]
            depth = depths[name]
            # 吸引子用圓圈大小表示深度
            size = 80 + depth * 200
            ax.scatter(cx, cy, s=size, c='red', edgecolor='white',
                      linewidth=2, zorder=5)
            ax.annotate(name, (cx, cy),
                       xytext=(5, 5), textcoords='offset points',
                       fontsize=8, color='white',
                       bbox=dict(boxstyle='round,pad=0.3',
                                facecolor='black', alpha=0.7))
        
        ax.set_xlabel('Intimacy', fontsize=11)
        ax.set_ylabel('Passion', fontsize=11)
        ax.set_title(title, fontsize=11)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect('equal')
    
    # 共用 colorbar
    cbar = fig.colorbar(contour, ax=axes, orientation='horizontal',
                         fraction=0.05, pad=0.12)
    cbar.set_label('Terrain potential (deeper = stronger attractor)',
                   fontsize=10)
    
    plt.suptitle(
        'Same character, different players = completely different terrain',
        fontsize=13, y=1.02
    )
    plt.savefig('/home/claude/fig1_terrain_comparison.png',
                dpi=130, bbox_inches='tight')
    plt.close()
    print("Figure 1 saved.")


# =============================================================
# 圖 2:三條軌跡,相同角色,不同玩家
# =============================================================

def simulate_trajectory(depths, player_type, n_turns=25, seed=42):
    """
    模擬一條關係軌跡
    簡化的動力系統:每輪加入玩家輸入 + 地形梯度 + 阻尼
    """
    np.random.seed(seed)
    
    # 起點都一樣(小雨的初始狀態)
    position = np.array([0.15, 0.10, 0.05])
    history = [position.copy()]
    velocity = np.zeros(3)
    
    # 不同玩家類型有不同的「輸入模式」
    if player_type == 'anxious':
        # 焦慮玩家:持續強推 Intimacy,但會觸發角色 Avoidance
        def get_input(turn, pos):
            base_push = np.array([0.08, 0.03, 0.03])
            # 角色對焦慮推力的反彈:輪次越多,反彈越強
            pushback = np.array([-0.04 - turn*0.003, 0, -0.02]) if turn > 5 else np.zeros(3)
            noise = np.random.normal(0, 0.02, 3)
            return base_push + pushback + noise
    
    elif player_type == 'secure':
        # 安全型玩家:穩定推進,給對方空間
        def get_input(turn, pos):
            base_push = np.array([0.05, 0.02, 0.04])
            noise = np.random.normal(0, 0.015, 3)
            return base_push + noise
    
    elif player_type == 'avoidant':
        # 迴避玩家:不太推進,保持距離
        def get_input(turn, pos):
            base_push = np.array([0.02, 0.005, 0.015])
            noise = np.random.normal(0, 0.01, 3)
            return base_push + noise
    
    # 地形梯度函數
    def terrain_gradient(pos, depths, eps=0.01):
        grad = np.zeros(3)
        current = compute_terrain(pos, depths)
        for i in range(3):
            shifted = pos.copy()
            shifted[i] += eps
            grad[i] = (compute_terrain(shifted, depths) - current) / eps
        return -grad  # 往下坡
    
    # 模擬
    for turn in range(n_turns):
        player_input = get_input(turn, position)
        terrain = terrain_gradient(position, depths) * 0.08
        
        velocity = velocity * 0.7 + player_input + terrain
        position = np.clip(position + velocity, 0, 1)
        history.append(position.copy())
    
    return np.array(history)


def plot_three_trajectories():
    """
    同一張地形圖上畫三條不同玩家類型的軌跡
    """
    # 用焦慮玩家 × 迴避角色的地形當背景
    # 這樣可以看到:不同軌跡在「同一地形」上如何收束到不同吸引子
    
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5))
    
    scenarios = [
        ('anxious', 'anxious_player_avoidant_char',
         'Anxious player → spirals into Rupture',
         'crimson'),
        ('secure', 'secure_player_avoidant_char',
         'Secure player → climbs to Companionate',
         'forestgreen'),
        ('avoidant', 'avoidant_player_avoidant_char',
         'Avoidant player → drifts to parallel lines',
         'steelblue'),
    ]
    
    resolution = 60
    I = np.linspace(0, 1, resolution)
    P = np.linspace(0, 1, resolution)
    II, PP = np.meshgrid(I, P)
    C_slice = 0.5
    
    for ax, (player_type, scenario, title, color) in zip(axes, scenarios):
        depths = get_depths_for_scenario(scenario)
        
        # 畫地形
        TT = np.zeros_like(II)
        for i in range(resolution):
            for j in range(resolution):
                pos = np.array([II[i,j], PP[i,j], C_slice])
                TT[i,j] = compute_terrain(pos, depths)
        
        ax.contourf(II, PP, TT, levels=15, cmap='RdYlBu_r', alpha=0.6)
        ax.contour(II, PP, TT, levels=8, colors='gray',
                   linewidths=0.3, alpha=0.4)
        
        # 模擬軌跡
        trajectory = simulate_trajectory(depths, player_type, n_turns=25, seed=42)
        
        # 畫軌跡(2D 投影到 I-P 平面)
        x = trajectory[:, 0]
        y = trajectory[:, 1]
        
        # 用漸變色表示時間推移
        for i in range(len(x) - 1):
            alpha = 0.3 + 0.7 * (i / len(x))
            ax.plot(x[i:i+2], y[i:i+2], color=color,
                   alpha=alpha, linewidth=2.5)
        
        # 標記起點和終點
        ax.scatter(x[0], y[0], s=100, c='black', marker='o',
                  edgecolor='white', linewidth=2, zorder=10,
                  label='Start')
        ax.scatter(x[-1], y[-1], s=200, c=color, marker='*',
                  edgecolor='white', linewidth=2, zorder=10,
                  label='End')
        
        # 標記吸引子(只標主要的)
        for name, attr in ATTRACTORS.items():
            if depths.get(name, 0) < 0.4:
                continue
            cx, cy = attr['center'][0], attr['center'][1]
            ax.scatter(cx, cy, s=60, c='white', marker='o',
                      edgecolor='red', linewidth=1.5, zorder=7)
            ax.annotate(name.replace('\n', ' '), (cx, cy),
                       xytext=(8, 0), textcoords='offset points',
                       fontsize=7, color='darkred')
        
        ax.set_xlabel('Intimacy', fontsize=11)
        ax.set_ylabel('Passion', fontsize=11)
        ax.set_title(title, fontsize=11)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.legend(loc='upper right', fontsize=8)
        ax.set_aspect('equal')
    
    plt.suptitle(
        'Three different players, same character = three different endings',
        fontsize=13, y=1.02
    )
    plt.tight_layout()
    plt.savefig('/home/claude/fig2_three_trajectories.png',
                dpi=130, bbox_inches='tight')
    plt.close()
    print("Figure 2 saved.")


# =============================================================
# 圖 3:Liberation 軌跡 — 動態軌跡的力量
# =============================================================

def plot_liberation_trajectory():
    """
    Liberation 是整個系統最特別的吸引子
    它不能用當前位置判定,必須看軌跡形狀
    這張圖展示 Liberation 的「先升後降」軌跡
    """
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    
    # 手動構造一條理想的 Liberation 軌跡
    n_turns = 25
    t = np.linspace(0, 1, n_turns)
    
    # Intimacy:先升到高點,再主動下降
    intimacy = np.zeros(n_turns)
    for i, x in enumerate(t):
        if x < 0.65:
            # 穩定上升到峰值
            intimacy[i] = 0.15 + 0.65 * (x / 0.65)
        else:
            # 主動下降(角色選擇離開)
            descent_phase = (x - 0.65) / 0.35
            intimacy[i] = 0.80 - 0.15 * descent_phase
    
    # Passion:中度,跟隨 Intimacy 但幅度小
    passion = 0.10 + 0.35 * intimacy
    
    # Commitment:先升後降,但下降更顯著
    commitment = np.zeros(n_turns)
    for i, x in enumerate(t):
        if x < 0.7:
            commitment[i] = 0.05 + 0.55 * (x / 0.7)
        else:
            descent_phase = (x - 0.7) / 0.3
            commitment[i] = 0.60 - 0.20 * descent_phase
    
    turns = np.arange(n_turns)
    
    # 左圖:三個維度隨時間的變化
    ax1 = axes[0]
    ax1.plot(turns, intimacy, color='crimson', linewidth=2.5,
             label='Intimacy', marker='o', markersize=4)
    ax1.plot(turns, passion, color='orange', linewidth=2.5,
             label='Passion', marker='s', markersize=4)
    ax1.plot(turns, commitment, color='steelblue', linewidth=2.5,
             label='Commitment', marker='^', markersize=4)
    
    # 標記峰值
    peak_idx = np.argmax(intimacy)
    ax1.axvline(x=peak_idx, color='gray', linestyle='--', alpha=0.5)
    ax1.annotate('Peak reached\n(she allowed herself\nto feel close)',
                 xy=(peak_idx, intimacy[peak_idx]),
                 xytext=(peak_idx-7, 0.95),
                 fontsize=9, ha='center',
                 arrowprops=dict(arrowstyle='->', color='gray'))
    
    # 標記轉折
    ax1.annotate('She chooses to leave\n(not because she stopped loving)',
                 xy=(n_turns-2, intimacy[-1]),
                 xytext=(n_turns-4, 0.3),
                 fontsize=9, ha='center',
                 arrowprops=dict(arrowstyle='->', color='gray'))
    
    ax1.set_xlabel('Turn', fontsize=11)
    ax1.set_ylabel('Value', fontsize=11)
    ax1.set_title('Liberation: the shape of the trajectory IS the ending',
                  fontsize=12)
    ax1.set_ylim(0, 1)
    ax1.legend(loc='lower left')
    ax1.grid(True, alpha=0.3)
    
    # 右圖:3D 軌跡
    ax2 = fig.add_subplot(122, projection='3d')
    
    # 軌跡本身
    for i in range(n_turns - 1):
        alpha = 0.3 + 0.7 * (i / n_turns)
        ax2.plot(intimacy[i:i+2], passion[i:i+2], commitment[i:i+2],
                color='crimson', alpha=alpha, linewidth=2)
    
    # 起點終點
    ax2.scatter(intimacy[0], passion[0], commitment[0],
               s=100, c='black', marker='o', label='Start')
    ax2.scatter(intimacy[peak_idx], passion[peak_idx], commitment[peak_idx],
               s=150, c='gold', marker='*', label='Peak',
               edgecolor='black', linewidth=1)
    ax2.scatter(intimacy[-1], passion[-1], commitment[-1],
               s=200, c='purple', marker='*', label='Liberation',
               edgecolor='white', linewidth=2)
    
    # 畫出 Liberation 吸引子的中心
    lib_center = ATTRACTORS['Liberation']['center']
    ax2.scatter(*lib_center, s=300, c='purple', marker='o',
               alpha=0.3, edgecolor='purple', linewidth=2)
    
    ax2.set_xlabel('Intimacy')
    ax2.set_ylabel('Passion')
    ax2.set_zlabel('Commitment')
    ax2.set_title('3D trajectory view', fontsize=12)
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.set_zlim(0, 1)
    ax2.legend(loc='upper left')
    
    plt.suptitle(
        'The Liberation ending cannot be detected by position alone —\n'
        'only trajectory shape reveals it',
        fontsize=12, y=1.02
    )
    plt.tight_layout()
    plt.savefig('/home/claude/fig3_liberation.png',
                dpi=130, bbox_inches='tight')
    plt.close()
    print("Figure 3 saved.")


# =============================================================
# 圖 4:依附陷阱的震盪模式
# =============================================================

def plot_attachment_trap():
    """
    展示 Anxious-Avoidant Trap 的軌跡特徵:震盪
    跟穩定上升 / 穩定下降對比
    """
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    
    n_turns = 25
    turns = np.arange(n_turns)
    
    # 模擬三種軌跡的 Intimacy
    np.random.seed(42)
    
    # 健康上升(安全型玩家)
    healthy = 0.15 + np.cumsum(np.random.normal(0.025, 0.015, n_turns))
    healthy = np.clip(healthy, 0, 1)
    
    # 焦慮-迴避陷阱(震盪模式)
    trap = np.zeros(n_turns)
    trap[0] = 0.15
    for i in range(1, n_turns):
        # 模擬追退循環
        cycle_phase = (i % 6) / 6.0  # 每 6 輪一個週期
        if cycle_phase < 0.3:
            # 玩家追:Intimacy 短暫上升
            trap[i] = trap[i-1] + np.random.uniform(0.04, 0.08)
        elif cycle_phase < 0.5:
            # 角色退:Intimacy 大幅下降
            trap[i] = trap[i-1] - np.random.uniform(0.06, 0.1)
        else:
            # 短暫穩定
            trap[i] = trap[i-1] + np.random.normal(0, 0.02)
        trap[i] = np.clip(trap[i], 0.1, 0.7)
    
    # 主動下降(Liberation 前半段的反面:放棄而非救贖)
    giving_up = 0.15 + np.cumsum(np.random.normal(0.03, 0.02, n_turns))
    giving_up[15:] = giving_up[15] + np.cumsum(np.random.normal(-0.04, 0.015, n_turns - 15))
    giving_up = np.clip(giving_up, 0, 1)
    
    # 左圖:三條軌跡對比
    ax1 = axes[0]
    ax1.plot(turns, healthy, color='forestgreen', linewidth=2.5,
             label='Secure growth → Companionate', marker='o', markersize=4)
    ax1.plot(turns, trap, color='crimson', linewidth=2.5,
             label='Anxious-Avoidant oscillation → Rupture',
             marker='s', markersize=4)
    ax1.plot(turns, giving_up, color='steelblue', linewidth=2.5,
             label='Gradual withdrawal → Mutual Ending',
             marker='^', markersize=4)
    
    ax1.set_xlabel('Turn', fontsize=11)
    ax1.set_ylabel('Intimacy', fontsize=11)
    ax1.set_title('Three trajectory shapes, three endings',
                  fontsize=12)
    ax1.set_ylim(0, 1)
    ax1.legend(loc='upper left', fontsize=9)
    ax1.grid(True, alpha=0.3)
    
    # 右圖:震盪度計算
    ax2 = axes[1]
    
    def compute_oscillation_series(trajectory, window=6):
        """對每個時間點計算過去 window 輪的震盪度"""
        osc = np.zeros(len(trajectory))
        for t in range(window, len(trajectory)):
            segment = trajectory[t-window:t]
            flips = 0
            for i in range(1, len(segment) - 1):
                prev_dir = segment[i] - segment[i-1]
                next_dir = segment[i+1] - segment[i]
                if prev_dir * next_dir < 0:
                    flips += 1
            osc[t] = flips / (window - 1)
        return osc
    
    osc_healthy = compute_oscillation_series(healthy)
    osc_trap = compute_oscillation_series(trap)
    osc_giveup = compute_oscillation_series(giving_up)
    
    ax2.plot(turns, osc_healthy, color='forestgreen', linewidth=2.5,
             label='Secure growth', marker='o', markersize=4)
    ax2.plot(turns, osc_trap, color='crimson', linewidth=2.5,
             label='Anxious-Avoidant', marker='s', markersize=4)
    ax2.plot(turns, osc_giveup, color='steelblue', linewidth=2.5,
             label='Gradual withdrawal', marker='^', markersize=4)
    
    # 標記陷阱閾值
    ax2.axhline(y=0.3, color='red', linestyle='--', alpha=0.5,
                label='Trap threshold (0.3)')
    
    ax2.set_xlabel('Turn', fontsize=11)
    ax2.set_ylabel('Oscillation score', fontsize=11)
    ax2.set_title('Oscillation reveals the attachment trap',
                  fontsize=12)
    ax2.set_ylim(0, 1)
    ax2.legend(loc='upper right', fontsize=9)
    ax2.grid(True, alpha=0.3)
    
    plt.suptitle(
        'Attachment trap has a mathematical signature: oscillation',
        fontsize=12, y=1.02
    )
    plt.tight_layout()
    plt.savefig('/home/claude/fig4_attachment_trap.png',
                dpi=130, bbox_inches='tight')
    plt.close()
    print("Figure 4 saved.")


# =============================================================
# 執行所有繪圖
# =============================================================

if __name__ == '__main__':
    plot_terrain_comparison()
    plot_three_trajectories()
    plot_liberation_trajectory()
    plot_attachment_trap()
    print("\nAll 4 figures generated.")

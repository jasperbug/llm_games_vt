# MVP 工程規格:語音輸入 → 向量更新 → 角色演出 最小可行流程

> **文件性質:** 交付工程師的開發規格
> **版本:** v1.0 (Locked)
> **日期:** 2026-04-21
> **對應階段:** Phase 0A Week 1-2(MVP Pilot)
> **狀態:** 已審核,可開工。實作中若遇到本文件未涵蓋的問題,回報 PM 但不自行改變設計。
> **前置閱讀:** `project_overview.md`、`relationship_dynamics_spec.md`、`character_performance_prompts.md`
> **文件目的:** 定義端到端 MVP 的模組邊界、資料結構、介面契約與驗收標準,讓工程師能獨立動工。

---

## 0. 閱讀指南

這份是**執行規格**,不是產品論述。產品層面的為什麼看 `project_overview.md` 和 `core_thesis_v3.md`。這份只講「做什麼、做到什麼程度、怎麼驗收」。

三個層次:
- **Section 1-3**: 範圍與架構(PM / 技術 lead 必讀)
- **Section 4-8**: 模組規格(開發者實作時逐條對照)
- **Section 9-11**: 交付、驗收、測試(QA / 結案用)
- **Section 12-13**: 已鎖定決策與啟動檢查清單

---

## 1. MVP 範圍定義

### 1.1 這個 MVP 要驗證什麼

一句話:**「語音輸入經由 LLM 判讀更新三維關係向量,驅動角色產出六欄位演出結構」這個核心流程能跑通,且角色會展現出符合心理學設定的行為差異。**

具體要驗證:
1. 狀態更新 agent 能穩定輸出合法 JSON(可被解析,欄位完整)
2. 三個關係維度(Intimacy / Passion / Commitment)會**不同步**變化(不退化成單一好感度)
3. 角色演出 agent 能產出六欄位結構,且欄位之間有「不一致」的戲劇張力
4. 端到端延遲在可接受範圍內(單輪 < 6 秒)
5. 同一個角色、不同玩家風格(由狀態 agent 的判斷體現)能走到不同結局

### 1.2 In Scope

| 模組 | 範圍 |
|---|---|
| STT | Whisper Large v3 本地,輸入音檔或麥克風,輸出純文字 transcript |
| 狀態更新 Agent | Gemma 4 E4B,輸入玩家發話 + 狀態,輸出 JSON delta + mood + withdrawal + private_thought |
| 關係向量 | Python dataclass,只做 position 累加更新 + history 紀錄 |
| 角色演出 Agent | Gemma 4 E4B,依 `character_performance_prompts.md` Section 5 的錨點架構,輸出六欄位 JSON |
| 結局判定 | Python,turn count 或 withdrawal 觸發,距離最近吸引子勝出 |
| CLI 呈現層 | 打字機效果可選,先 print 也行;僅顯示 physical / spoken / leak |
| 對話歷史 | 存**全部六欄位**(含玩家看不到的 inner/subtext/withheld),供日後結局揭露使用 |
| 角色設定 | 只實作**林小雨**一個角色,從 YAML 載入 |
| 結局 | 只實作**兩條**:Companionate Love、Incompatibility(+ 一條保底 Bittersweet) |

### 1.3 Out of Scope(明確不做,避免誤會)

| 功能 | 為何不做 | 何時加 |
|---|---|---|
| 聲學特徵擷取(OpenSMILE、pitch、停頓) | 加一倍 pipeline 但 MVP 用不到 | Phase 0A Week 4+ |
| 玩家風格推測 Agent | 用 config 寫死 baseline 代替 | Phase 0A Week 5 |
| 意圖分類 Agent | 狀態更新 agent 直接處理所有輸入 | Phase 0B |
| 導演 Agent | 硬性 turn count 分 beat 代替 | Phase 0B |
| 對話壓縮 Agent | 直接塞最近 5 輪原始對話 | 超過 15 輪對話再加 |
| 守門 / Agency Agent | 讓問題發生才知道要補什麼 | Phase 0B |
| 地形力、阻尼、結構性上限 | MVP 先純累加驗證 loop | Phase 0A Week 3+ |
| 六個完整吸引子 | 先 2 + 1 保底 | Phase 0A Week 4+ |
| 地形視覺化工具 | 沒地形力沒意義 | Phase 0A Week 3+ |
| 結局後揭露系統 | 資料都有存,呈現延後 | Phase 0A Week 5+ |
| 打字機特效 / 環境音 / UI 美化 | 純文字 CLI 即可 | Phase 2 |

**但是**:day 1 就要**保留音檔原始資料**,之後加聲學特徵時不用重錄。

---

## 2. 系統架構

### 2.1 單輪流程圖

```
玩家開口
    │
    ▼
┌─────────────────────────────────┐
│ M1: STT Wrapper (Whisper)       │
│   input:  audio blob            │
│   output: transcript (str)      │
└─────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────┐
│ M2: State Update Agent (E4B)    │
│   input:  transcript,           │
│           current CharacterState,│
│           recent dialogue (5)    │
│   output: StateUpdatePayload    │
└─────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────┐
│ M4: RelationshipVector.update() │
│   position += delta             │
│   history.append(snapshot)      │
│ (純 Python,no LLM)              │
└─────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────┐
│ M3: Character Performance (E4B) │
│   input:  identity anchors,     │
│           updated CharacterState,│
│           recent dialogue        │
│   output: PerformancePayload    │
│           (六欄位 JSON)          │
└─────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────┐
│ M6: CLI Presenter               │
│   顯示 physical + spoken + leak │
│   (inner/subtext/withheld 入庫) │
└─────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────┐
│ M5: Ending Checker              │
│   if turn >= 22 or              │
│      withdrawal > 0.85:         │
│     → trigger ending            │
│   else:                         │
│     → next turn                 │
└─────────────────────────────────┘
```

### 2.2 架構原則

- **兩個 LLM agent 序列執行**:狀態更新 → 角色演出。兩者讀**同一份**更新後的狀態,但各自的 prompt 獨立組裝。
- **狀態永遠是單一真實來源**:CharacterState 物件存記憶體,每輪結束序列化成 JSON 存檔。
- **所有 LLM 輸出都要走 schema 驗證**:用 `pydantic` 驗證 JSON payload,失敗就重試(上限 2 次),都失敗就 log + 跳過本輪 delta(但不 crash)。
- **對話歷史永遠完整保存**:玩家看不到的欄位也存,供結局揭露用。

### 2.3 執行環境假設

- 開發機:Mac Mini M2 16GB RAM 起
- LLM runtime:Ollama(`gemma4:e4b` 與 `gemma4:e2b` 都先 pull 下來)
- Python 3.11+
- 語言:Python 為主,YAML 設定檔,Markdown 劇本

**先決條件(Week 0 必須驗證,阻斷條件)**:
- [ ] Mac Mini 能同時載入兩個 Gemma 4 E4B 實例且不 OOM
  - 若否,降級方案:狀態更新 agent 改用 E2B(本規格允許)
- [ ] Whisper Large v3 中文 transcript 錯誤率可接受(抽 20 句驗證,WER < 15%)
  - 若否,降級方案:先支援鍵盤文字輸入(留 STT 介面但不強制啟用)
- [ ] `format="json"` 在 Gemma 4 E4B 穩定度 > 90%(20 次呼叫看失敗率)

---

## 3. 核心資料結構

所有資料結構用 Python `dataclass` 或 `pydantic.BaseModel` 定義,方便序列化 + schema 驗證。

### 3.1 CharacterState(總狀態)

```python
from pydantic import BaseModel
from typing import List, Optional
import numpy as np

class Personality(BaseModel):
    neuroticism: float       # 0-1
    extraversion: float
    openness: float
    agreeableness: float
    conscientiousness: float

class AttachmentBaseline(BaseModel):
    anxiety: float       # 0-1
    avoidance: float

class AttachmentActivation(BaseModel):
    anxiety_now: float
    avoidance_now: float
    last_trigger_reason: Optional[str] = None

class Attachment(BaseModel):
    baseline: AttachmentBaseline
    activation: AttachmentActivation

class Mood(BaseModel):
    pleasure: float      # -1 ~ +1
    arousal: float       # 0 ~ 1
    dominance: float     # 0 ~ 1
    withdrawal_intent: float  # 0 ~ 1

class CharacterState(BaseModel):
    name: str
    personality: Personality    # immutable in session
    attachment: Attachment
    relationship: "RelationshipVector"
    mood: Mood
    private_thoughts: str       # 最新一句內心獨白,每輪可更新
    current_activity: str       # 例:「擦杯子」
    environment: str            # 例:「下午四點,店裡剩兩桌客人」
    secrets: List["Secret"]     # 見 3.4
```

### 3.2 RelationshipVector

```python
class RelationshipVector(BaseModel):
    intimacy: float
    passion: float
    commitment: float
    history: List[List[float]] = []   # 每輪 snapshot,shape (N, 3)

    def as_array(self) -> np.ndarray:
        return np.array([self.intimacy, self.passion, self.commitment])

    def update(self, delta: np.ndarray):
        """純累加,MVP 不算地形力、不算阻尼"""
        new_pos = np.clip(self.as_array() + delta, 0.0, 1.0)
        self.history.append(self.as_array().tolist())
        if len(self.history) > 30:
            self.history.pop(0)
        self.intimacy, self.passion, self.commitment = new_pos.tolist()

    def distance_to(self, target: np.ndarray) -> float:
        return float(np.linalg.norm(self.as_array() - target))
```

### 3.3 StateUpdatePayload(狀態更新 agent 的輸出 schema)

```python
class Delta(BaseModel):
    intimacy: float   # -0.1 ~ +0.1
    passion: float
    commitment: float

class StateUpdatePayload(BaseModel):
    delta: Delta
    mood_update: Mood
    attachment_avoidance_triggered: bool
    attachment_anxiety_triggered: bool
    private_thought: str            # 替換 CharacterState.private_thoughts
    reasoning: str                  # 1-2 句解釋,供 debug log
```

**約束(要在 prompt 和 validator 都強制)**:
- Delta 每個維度絕對值 ≤ 0.1
- 一般輕鬆對話 delta 在 ±0.02 左右
- 重要時刻(脆弱分享、衝突)可到 ±0.08
- 三個維度可以方向不同

### 3.4 PerformancePayload(角色演出 agent 的輸出)

```python
class PerformancePayload(BaseModel):
    inner_state_before: str
    physical_action: str
    spoken_line: str
    subtext: str
    withheld_thought: str
    emotional_leak: str
```

**欄位定義、寫作原則、few-shot 範例**:完全依據 `character_performance_prompts.md` Section 2 與 Section 6。工程師不需重新發明,直接照抄該文件的原則與範例即可。

### 3.5 Attractor(結局定義)

```python
class Attractor(BaseModel):
    id: str
    center: List[float]          # [I, P, C]
    basin_radius: float          # MVP 固定 0.25
    min_turn_count: int          # 在此 turn 之前不觸發
    scene_template_path: str     # 指向 content/endings/*.md
    drama_signature: str         # 一句話概念,debug 用
```

MVP 只定義三個,完整清單見 Section 7。

### 3.6 TurnRecord(對話歷史中的單輪紀錄)

```python
class TurnRecord(BaseModel):
    turn_number: int
    timestamp: str
    player_transcript: str
    player_audio_path: Optional[str] = None   # 保留原始音檔(Post-MVP 會用)
    state_before: CharacterState
    state_update: StateUpdatePayload
    state_after: CharacterState
    performance: PerformancePayload
```

**重要:每輪結束都要序列化寫檔**(JSONL 格式,每行一個 TurnRecord)。存在 `data/sessions/{session_id}/turns.jsonl`。這是結局後揭露系統的資料基礎。

---

## 4. 模組規格

### M1. STT Wrapper

**職責**:把音檔轉成中文 transcript。

**介面**:
```python
class STT:
    def __init__(self, model_name: str = "whisper-large-v3", device: str = "auto"): ...
    def transcribe(self, audio_path: str) -> str: ...
    def transcribe_from_mic(self, timeout_seconds: int = 30) -> tuple[str, str]:
        """return (transcript, saved_audio_path)"""
```

**實作要點**:
- 用 `faster-whisper` 或 `openai-whisper`,前者速度較快
- 錄音用 `sounddevice` + `soundfile`,存成 16kHz mono WAV
- 音檔路徑規則:`data/sessions/{session_id}/audio/{turn_number:03d}.wav`
- 提供鍵盤文字 fallback 的入口(`transcribe_text_input() -> str`),MVP 階段預設開啟

**MVP 特性**:只回傳純文字,不做聲學分析。**但音檔一定要存**。

### M2. State Update Agent

**職責**:讀當前狀態 + 玩家這輪發話,輸出 delta、mood、withdrawal、新內心獨白。

**介面**:
```python
class StateUpdateAgent:
    def __init__(self, model_name: str = "gemma4:e4b"): ...
    def update(
        self,
        character_state: CharacterState,
        recent_dialogue: List[TurnRecord],   # 最多取最近 5 輪
        player_transcript: str,
    ) -> StateUpdatePayload: ...
```

**Prompt 骨架**(寫在 `prompts/state_update_agent.md`):

```
你是關係狀態更新助手。你的工作是判斷玩家這輪發話對「角色當前關係狀態」的影響,輸出結構化 JSON。

# 角色資訊
名字:{name}
人格摘要:{personality_desc}
依附類型:{attachment_desc}
她的秘密(幫助你判斷哪些話題會觸發防衛):
{secrets_brief}

# 當前狀態
關係位置:Intimacy={I:.2f}, Passion={P:.2f}, Commitment={C:.2f}
情緒:pleasure={pl:.2f}, arousal={ar:.2f}, dominance={do:.2f}
撤退意圖:{wi:.2f}
依附啟動:anxiety_now={an:.2f}, avoidance_now={av:.2f}
她此刻內心獨白:{private_thoughts}

# 最近對話(僅供參考上下文)
{recent_dialogue_formatted}

# 本輪玩家發話
「{transcript}」

# 任務
判斷這句話如何改變她的狀態。輸出以下 JSON,**不要輸出任何其他文字**:

{{
  "delta": {{
    "intimacy": <-0.1 到 +0.1>,
    "passion": <-0.1 到 +0.1>,
    "commitment": <-0.1 到 +0.1>
  }},
  "mood_update": {{
    "pleasure": <-1 到 +1>,
    "arousal": <0 到 1>,
    "dominance": <0 到 1>,
    "withdrawal_intent": <0 到 1>
  }},
  "attachment_avoidance_triggered": <bool>,
  "attachment_anxiety_triggered": <bool>,
  "private_thought": "<一句話,她此刻的內心獨白,第一人稱>",
  "reasoning": "<1-2 句解釋你的判斷>"
}}

# 判斷原則
1. Delta 絕對值 ≤ 0.1。一般閒聊在 ±0.02;重要時刻可到 ±0.08。
2. 三個維度可方向不同(例:親密 +0.05 但承諾 -0.02,她靠近了但不確定是否想繼續)。
3. 玩家若觸碰她的秘密或防衛區域,可能觸發迴避,withdrawal_intent 上升。
4. 玩家若脆弱分享真實情緒,可能降低她的迴避、提升親密。
5. private_thought 不是 delta 的理由,是她**此刻**真實的心理聲音。可以跟她外在行為完全不同。
```

**呼叫設定**:
- `temperature=0.3`(狀態判斷要穩定)
- `format="json"`
- `num_predict=400`
- 若回傳非法 JSON 或 schema 驗證失敗,重試最多 2 次(temperature 降至 0.1);仍失敗則回傳「zero delta」的保底 payload + log warning

### M3. Character Performance Agent

**職責**:讀身份錨點 + 更新後的狀態,產出六欄位演出結構。

**介面**:
```python
class CharacterPerformanceAgent:
    def __init__(
        self,
        character_yaml_path: str,
        few_shots_yaml_path: str,
        model_name: str = "gemma4:e4b"
    ): ...
    def perform(
        self,
        character_state: CharacterState,
        recent_dialogue: List[TurnRecord],
        player_transcript: str,
    ) -> PerformancePayload: ...
```

**Prompt 架構**:完全照 `character_performance_prompts.md` Section 4-5 的五錨點架構。其中:
- **錨點 1(身份本質)**:從 `content/characters/xiaoyu.yaml` 載入,不改。
- **錨點 2(演出原則)**:共用,放 `prompts/performance_principles.md`。
- **錨點 3(狀態快照)**:用該文件 Section 5.3 的 `*_to_description()` 轉譯函數,**工程師要實作這些函數**(在 `prompts/state_templates.py`)。
- **錨點 4(最近事件)**:MVP **不壓縮**,直接把最近 5 輪的 `{turn_number}: 玩家「...」→ 她「{spoken_line}」` 格式列出即可。
- **錨點 5(agency 指令)**:MVP **不使用**,錨點留空。

**Few-shot 範例**:從 `character_performance_prompts.md` Section 6 的 5 個範例抄入 `prompts/xiaoyu/few_shots.yaml`。

**呼叫設定**:
- `temperature=0.85`(保留演出創意)
- `top_p=0.9`
- `format="json"`
- `num_predict=500`
- 失敗重試策略同 M2

### M4. RelationshipVector 更新

純 Python,不需額外規格。實作已在 3.2 的 dataclass 內。

**注意事項**:
- 每輪 `update()` 後要呼叫 `CharacterState` 的 `attachment.activation.*_now` 更新,規則:
  - 若 `state_update.attachment_avoidance_triggered = true`,`avoidance_now = min(1.0, avoidance_now + 0.1)`
  - 若 `state_update.attachment_anxiety_triggered = true`,`anxiety_now = min(1.0, anxiety_now + 0.1)`
  - 若兩者皆 false,每輪自然衰減 0.03 回 baseline 方向

### M5. Ending Checker & Determiner

**職責**:判斷是否該結束、若結束則選哪個吸引子。

**介面**:
```python
class EndingChecker:
    def should_end(self, state: CharacterState, turn_count: int) -> bool: ...
    def determine(
        self, state: CharacterState, turn_count: int
    ) -> tuple[str, str]:
        """return (attractor_id, scene_text)"""
```

**`should_end` 規則**(MVP 只用這三條):
1. `turn_count >= 22` → True
2. `state.mood.withdrawal_intent > 0.85` → True(且 `turn_count >= 8`,避免開場就結束)
3. 否則 False

**`determine` 演算法**(MVP 簡化):
```python
def determine(state, turn_count):
    # 計算當前位置到每個 attractor 中心的距離
    candidates = []
    for attr in ATTRACTORS:
        if turn_count < attr.min_turn_count:
            continue
        dist = state.relationship.distance_to(np.array(attr.center))
        candidates.append((dist, attr))

    if not candidates:
        # 保底:走 bittersweet
        return ("bittersweet_default", load_scene("bittersweet_default"))

    candidates.sort(key=lambda x: x[0])
    winner = candidates[0][1]
    return (winner.id, load_scene(winner.id))
```

**結局場景文字**:從 `content/endings/*.md` 讀,直接 print 給玩家。結局揭露系統(回放 inner/withheld)MVP 不做,但 turns.jsonl 要確實存好,之後接。

### M6. CLI Presenter

**職責**:把 PerformancePayload 顯示給玩家。

```python
class CLIPresenter:
    def show_performance(self, payload: PerformancePayload): ...
    def prompt_player_input(self) -> str: ...
    def show_ending(self, scene_text: str): ...
```

**顯示規則**:
```
[灰色小字 / 斜體] {physical_action}
[正常色] {spoken_line}
[灰色小字] {emotional_leak}
```
MVP 用 `rich` 套件做顏色區隔即可。打字機效果可選(`rich.live` 或手動 `time.sleep(0.03)` 逐字印),不強制。

**絕對不顯示**:`inner_state_before`、`subtext`、`withheld_thought`。這三個只進 turns.jsonl。

### M7. GameLoop(主循環)

```python
class GameLoop:
    def __init__(self, character_yaml_path: str):
        self.state = load_character_state(character_yaml_path)
        self.stt = STT()
        self.state_agent = StateUpdateAgent()
        self.perf_agent = CharacterPerformanceAgent(character_yaml_path, ...)
        self.ending = EndingChecker()
        self.presenter = CLIPresenter()
        self.history: List[TurnRecord] = []
        self.turn_count = 0
        self.session_id = generate_session_id()

    def run(self):
        self.presenter.show_opening_scene(self.state)
        while True:
            self.turn_count += 1
            transcript, audio_path = self._get_player_input()

            state_before = self.state.copy(deep=True)
            update = self.state_agent.update(self.state, self.history[-5:], transcript)
            self._apply_state_update(update)

            performance = self.perf_agent.perform(self.state, self.history[-5:], transcript)
            self.presenter.show_performance(performance)

            self._record_turn(state_before, update, performance, transcript, audio_path)

            if self.ending.should_end(self.state, self.turn_count):
                attractor_id, scene = self.ending.determine(self.state, self.turn_count)
                self.presenter.show_ending(scene)
                self._save_session_summary(attractor_id)
                break
```

---

## 5. Prompt 檔案清單

| 檔案路徑 | 內容 | 來源 |
|---|---|---|
| `prompts/state_update_agent.md` | 狀態更新 agent prompt 模板 | 本文件 Section 4 M2 |
| `prompts/performance_principles.md` | 演出原則(錨點 2) | `character_performance_prompts.md` Section 5.2 |
| `prompts/xiaoyu/identity.md` | 小雨的身份本質(錨點 1) | `character_performance_prompts.md` Section 5.1 |
| `prompts/xiaoyu/few_shots.yaml` | 小雨的 5 個演出範例 | `character_performance_prompts.md` Section 6 |
| `prompts/xiaoyu/test_cases.yaml` | 測試集 | 本文件 Section 10 + `character_performance_prompts.md` Section 11.1 |
| `prompts/state_templates.py` | 狀態描述轉譯函數 | `character_performance_prompts.md` Section 5.3 |

---

## 6. 角色設定檔:`content/characters/xiaoyu.yaml`

```yaml
name: 林小雨

personality:
  neuroticism: 0.7
  extraversion: 0.3
  openness: 0.6
  agreeableness: 0.5
  conscientiousness: 0.8

attachment:
  baseline:
    anxiety: 0.65
    avoidance: 0.75
  activation:
    anxiety_now: 0.65
    avoidance_now: 0.75
    last_trigger_reason: null

relationship:
  intimacy: 0.15
  passion: 0.10
  commitment: 0.05
  history: []

mood:
  pleasure: 0.1
  arousal: 0.3
  dominance: 0.65
  withdrawal_intent: 0.2

private_thoughts: "你又來了。我以為你不會再來。"

current_activity: "擦杯子"

environment: "下午三點的台北巷弄咖啡店,下雨,店裡只有一兩個客人。"

secrets:
  - id: writing_novel
    description: "在寫一本小說,櫃台下有筆記本"
    reveal_triggers:
      - "intimacy >= 0.5 AND flag:respectful_curiosity"
      - "intimacy >= 0.7"
  - id: latte_is_ex_recipe
    description: "玩家點的拿鐵是前男友教她的配方"
    reveal_triggers:
      - "intimacy >= 0.6 AND commitment >= 0.4"
  - id: wanted_to_sell_shop
    description: "三個月前想把店頂讓,是玩家回來讓她留下"
    reveal_triggers:
      - "chapter >= 3 AND intimacy >= 0.65"
  - id: insomnia
    description: "輕度失眠,植物都是失眠時一盆一盆買的"
    reveal_triggers:
      - "flag:noticed_her_pain"
```

**玩家 baseline**(寫死在 `config/player_profile.yaml`):
```yaml
attachment:
  anxiety: 0.5
  avoidance: 0.3
personality:
  # 略,MVP 不實際使用,但留欄位給之後擴充
```

> **為什麼寫死這個組合:**
> anxiety=0.5, avoidance=0.3 落在「安全偏焦慮」區間。這讓小雨(恐懼迴避型)跟玩家的組合**容易收束到 Companionate**(主要結局線可被驗證),但在玩家話題過激時也**可能觸發迴避循環**(副結局線可被驗證)。
> MVP 這個 pilot 的目的是驗證 loop,不是驗證推測準確度,所以寫死是對的。

---

## 7. 結局定義

### 7.1 吸引子清單(MVP 版)

| id | center [I, P, C] | basin_radius | min_turn | scene 檔 |
|---|---|---|---|---|
| `companionate_love` | [0.75, 0.35, 0.65] | 0.25 | 18 | `content/endings/companionate_love.md` |
| `incompatibility` | [0.30, 0.25, 0.35] | 0.25 | 12 | `content/endings/incompatibility.md` |
| `bittersweet_default` | —(保底)— | — | — | `content/endings/bittersweet_default.md` |

### 7.2 結局場景文字(工程師不寫,由 PM/編劇提供)

三個 markdown 檔案的文案先由 PM 負責產出。工程師先用 placeholder:

```markdown
# content/endings/companionate_love.md

[PLACEHOLDER]
這是 Companionate Love 結局。
兩個克制的人,終於願意明天見。
```

工程師只負責讀檔印出,不處理文案。

---

## 8. 專案結構

```
voice_dating_sim/
├── README.md
├── pyproject.toml
├── config/
│   └── player_profile.yaml
├── content/
│   ├── characters/
│   │   └── xiaoyu.yaml
│   └── endings/
│       ├── companionate_love.md
│       ├── incompatibility.md
│       └── bittersweet_default.md
├── prompts/
│   ├── state_update_agent.md
│   ├── performance_principles.md
│   ├── state_templates.py
│   └── xiaoyu/
│       ├── identity.md
│       ├── few_shots.yaml
│       └── test_cases.yaml
├── src/
│   ├── __init__.py
│   ├── game_loop.py           # M7
│   ├── stt.py                 # M1
│   ├── agents/
│   │   ├── state_update.py    # M2
│   │   └── performance.py     # M3
│   ├── world/
│   │   ├── state.py           # CharacterState 及相關 schema
│   │   ├── vector.py          # M4
│   │   └── attractors.py      # 定義 ATTRACTORS
│   ├── endings/
│   │   └── determiner.py      # M5
│   └── presentation/
│       └── cli.py             # M6
├── tests/
│   ├── test_state_update.py
│   ├── test_performance.py
│   ├── test_vector.py
│   └── test_integration.py
├── data/
│   └── sessions/
│       └── .gitkeep
└── scripts/
    ├── run_game.py
    ├── run_test_suite.py
    └── verify_stack.py        # Week 0 驗證腳本
```

**依賴清單(pyproject.toml)**:

```toml
[project.dependencies]
pydantic = "^2.0"
ollama = "^0.3"
numpy = "^1.26"
faster-whisper = "^1.0"     # 或 openai-whisper
sounddevice = "^0.4"
soundfile = "^0.12"
pyyaml = "^6.0"
rich = "^13.0"

[project.optional-dependencies.dev]
pytest = "^7.0"
ruff = "^0.4"
```

---

## 9. 驗收標準

### 9.1 MVP 必過(阻斷條件,未達不能結案)

| 編號 | 標準 | 驗證方式 |
|---|---|---|
| AC-1 | StateUpdateAgent 輸出合法 JSON 比例 ≥ 90% | 自動跑 100 次 `test_cases.yaml`,計算成功率 |
| AC-2 | PerformanceAgent 輸出六欄位皆存在且非空 ≥ 85% | 同上 |
| AC-3 | 三個關係維度**不同步**變化 | 跑 20 輪對話 × 5 組,檢查是否有至少 40% 的輪次 delta 方向不一致 |
| AC-4 | 端到端單輪延遲 < 6 秒(Mac Mini M2 16GB)| 10 輪對話量測 p95 |
| AC-5 | 兩條主結局皆可觸發 | 手動設計兩種玩法,分別走到 Companionate 和 Incompatibility |
| AC-6 | session 結束後 `turns.jsonl` 可讀、欄位完整 | 人工檢視輸出檔 |

### 9.2 品質抽檢(人工評分,非阻斷但要記錄)

| 標準 | 目標 |
|---|---|
| PerformancePayload 的 `spoken_line` 符合角色口癖 | 主觀抽查 20 句,≥ 70% 「像小雨會說的話」 |
| `inner_state_before` 與 `spoken_line` 有明顯不一致 | ≥ 50% 輪次 |
| `withheld_thought` 是真的「壓下來的」而非「還沒說的」 | ≥ 60% |

此項不通過**不阻斷 MVP 結案**,但會列入下期待調校項。

### 9.3 明確不驗證的項目(MVP 不做,Post-MVP 才驗)

- 玩家風格推測準確度
- 試玩者「不合結局接受度」
- 地形函數合理性
- Liberation 吸引子觸發

---

## 10. 測試計畫

### 10.1 單元測試(開發邊寫邊補)

- `test_vector.py`:RelationshipVector.update() 的 clip、history 累積、distance_to 計算
- `test_state_update.py`:mock ollama,驗證 schema 驗證、重試、保底 payload
- `test_performance.py`:同上
- `test_attractors.py`:吸引子距離計算、結局選擇邏輯

### 10.2 整合測試

`tests/test_integration.py` 提供一個 mock-LLM 版本的 game loop,驗證:
- 15 輪對話能正常跑完
- 結局能觸發
- turns.jsonl 格式正確

### 10.3 Prompt 回歸測試集

`prompts/xiaoyu/test_cases.yaml`:包含至少 15 個測試案例,分三類:
1. **Baseline 一致性**(5 個):平穩對話,檢查人設不崩
2. **痛點觸發**(5 個):觸碰前男友、離開、秘密話題,檢查迴避啟動
3. **親密時刻**(5 個):玩家脆弱分享,檢查親密成長 + 角色克制

格式依 `character_performance_prompts.md` Section 11.1。每次改 prompt 後都要重跑。

### 10.4 Week 0 驗證腳本

`scripts/verify_stack.py` 要包含:
1. Ollama 是否能 load 兩個 E4B(印 VRAM 使用量)
2. Whisper 中文 transcript 20 句 WER 量測(給一組參考音檔)
3. Gemma 4 E4B `format="json"` 20 次呼叫穩定度

這個腳本是 Week 0 的 gate。三項皆通過才進 Week 1。

---

## 11. 里程碑與工期

| 週次 | 範圍 | 交付 |
|---|---|---|
| **Week 0** | 環境驗證 | `verify_stack.py` 全綠 + 降級方案確定 |
| **Week 1** | 骨架 + 單 agent | RelationshipVector、CharacterState、M2/M3 任一個能跑單輪 |
| **Week 2** | 端到端串接 | 兩個 agent 串起來 + M1 STT + M6 CLI + M5 結局判定 + 2 條結局 |
| **Week 2 末** | 驗收 | AC-1 ~ AC-6 全部量測,產出結案報告 |

**總工期 3 週**(Week 0 + Week 1 + Week 2)。單人可承接,兩人可並行(一人 LLM agent,一人 STT + 循環 + CLI)。

---

## 12. 已決策事項(工程師照做即可,不要再討論)

| 編號 | 決策 | 理由 |
|---|---|---|
| DEC-1 | 兩個 LLM agent **序列執行**(state → performance) | MVP 求簡單,不做非同步 |
| DEC-2 | 主力模型 **Gemma 4 E4B**,若 OOM 狀態 agent 可降 E2B | Mac Mini 容量考量 |
| DEC-3 | 錨點 4「最近事件」**不壓縮**,直接塞最近 5 輪 | context 夠,省一個 agent |
| DEC-4 | MVP 只做 **2 + 1 保底** 結局 | 驗證最小對比組 |
| DEC-5 | 玩家 baseline 寫死 anxiety=0.5, avoidance=0.3 | 見 Section 6 說明 |
| DEC-6 | 地形力 / 阻尼 / 結構性上限 **全部不做** | 純累加驗證 loop 是否合理 |
| DEC-7 | 結局後揭露系統 **不做**,但 turns.jsonl 要存完整六欄位 | 資料保留,UI 延後 |
| DEC-8 | CLI 呈現,打字機特效可選 | 不阻斷 MVP |
| DEC-9 | 鍵盤文字輸入 fallback **預設開啟** | 方便 debug 與 Whisper 降級 |
| DEC-10 | `data/sessions/{id}/turns.jsonl` 每輪 append 寫入 | 斷電可續跑的前提 |
| DEC-11 | PerformanceAgent 連續 3 輪 JSON 失敗時,**不中斷 session**,塞預設「沉默」payload(`physical_action="[沉默了很久]"`、`spoken_line=""`、其他欄位設空字串),並於 log 標記 `degraded=true` | 沉默是合法的戲劇表現,不是錯誤狀態;中斷 session 會讓測試資料中斷 |
| DEC-12 | `withdrawal_intent` 每輪結束後自然衰減 0.05(若本輪 `attachment_avoidance_triggered=false`),下限回到 baseline * 0.3,不低於 0 | 避免一次觸發就卡死在高位,也讓角色有自然回穩的可能 |
| DEC-13 | 秘密揭露邏輯 MVP **不實作旗標系統**。`secrets` 只作為狀態更新 agent 與角色演出 agent 的 prompt context,LLM 自行依情境決定透露程度 | 省掉 flag engine 與條件判定器,驗證 LLM 能否自洽運用 secrets 資訊;若不行再加 flag 系統 |
| DEC-14 | 音檔 MVP **不自動清理**,保留完整 session 目錄 | Post-MVP 聲學特徵上線時需要歷史資料回跑;硬碟不夠再手動歸檔 |

---

## 13. 附錄:開發啟動檢查清單

開發者拿到這份文件後,第一週的行動清單:

- [ ] 讀完 `project_overview.md`、`core_thesis_v3.md`(理解 why)
- [ ] 讀完 `character_performance_prompts.md`(理解角色 agent 的完整設計)
- [ ] 讀完本文件(理解 MVP 邊界)
- [ ] 安裝 Ollama,pull `gemma4:e4b` 和 `gemma4:e2b`
- [ ] 跑 `verify_stack.py`(自己寫),確認 Week 0 三項通過
- [ ] 依 Section 8 建立專案骨架
- [ ] 把 `character_performance_prompts.md` 的 prompt 內容抄入 `prompts/` 目錄
- [ ] 先實作 M2 StateUpdateAgent + M4 RelationshipVector,寫 unit test
- [ ] 再實作 M3 PerformanceAgent,跑 10 個 test case 看穩定度
- [ ] 串 M1 + M5 + M6 + M7
- [ ] 手動跑完整 1 次 session,確認結局能觸發
- [ ] 補整合測試
- [ ] 跑驗收標準(Section 9),產出結案報告

---

## 結語

這份 MVP 規格的設計原則是:**只做能驗證「loop 是否合理 × 角色是否有戲」的最小集合**。

所有被刪減的功能(聲學特徵、風格推測、導演、壓縮、地形力、完整吸引子...)都**有明確的下一階段入口**,不會變成技術債,而是按設計排程上線。

工程師的任務不是「做出一個遊戲」,是「做出一個能讓 PM 判斷『這套動力系統值不值得繼續投資 3 個月』的實驗裝置」。

MVP 驗收通過後進 Phase 0A Week 3+,開始處理地形力、玩家風格推測、導演 agent 等進階系統。

— 文件結束 —

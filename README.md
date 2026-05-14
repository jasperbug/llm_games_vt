# Voice Dating Sim MVP

一個本地執行的 voice-first 關係模擬 MVP。玩家透過文字或未來的語音輸入與角色「小雨」互動，系統會在每一輪更新角色內在狀態、關係向量與演出回應，最後依照互動軌跡收束到不同結局。

目前專案狀態：Locked v1.0 MVP 工程骨架已可在本機跑文字輸入版。GitHub remote 尚未設定。

## 核心功能

- 本地 Ollama LLM 推理，不依賴雲端 API。
- `StateUpdateAgent` 依照玩家輸入更新角色狀態、心情、依附啟動與關係向量。
- `CharacterPerformanceAgent` 依照角色設定、狀態快照與近期對話生成小雨的演出 payload。
- CLI 呈現每輪的動作、台詞與情緒洩漏。
- Session 逐輪寫入 `data/sessions/{session_id}/turns.jsonl`。
- Session 結束時輸出 summary 與結局。
- 內建三個 MVP 結局文案：
  - `companionate_love`
  - `incompatibility`
  - `bittersweet_default`
- Week 0 stack verification 腳本可檢查 Python、Ollama、模型、JSON mode 與可選 Whisper WER。

## Locked v1.0 決策

- Performance agent 連續 JSON 失敗時使用「沉默」payload，不中斷 session。
- `withdrawal_intent` 每輪自然衰減 `0.05`，避免卡死高位。
- 秘密不做 flag engine，只作為 LLM context 材料。
- 音檔不自動清理，session audio 設計上保留。
- 實作中若遇到規格未涵蓋的問題，回報 PM，不自行改變設計。

## 系統需求

- Windows PowerShell
- Python `3.11+`
- Ollama
- 本機模型：
  - `gemma4:e4b`
  - `gemma4:e2b`
- 建議硬體：
  - 16 GB RAM 以上
  - NVIDIA GPU 可改善推理速度，但不是文字版 smoke test 的硬性條件

本機目前已驗證環境：

- Python `3.11.2`
- Ollama service 可連線
- `gemma4:e4b` 與 `gemma4:e2b` 已安裝
- JSON mode gate 通過
- `faster-whisper` 已安裝
- Whisper WER 因缺 reference manifest，目前為 skipped

## 快速啟動

在 PowerShell 中執行：

```powershell
cd E:\LLM_game
powershell -ExecutionPolicy Bypass -File E:\LLM_game\scripts\verify_local.ps1
powershell -ExecutionPolicy Bypass -File E:\LLM_game\scripts\start_game.ps1
```

`verify_local.ps1` 會使用專案內的 `.venv` 執行 stack verification。`start_game.ps1` 會啟動文字輸入版 CLI 遊戲。

## 從零安裝

如果是在一台新的 Windows 機器上重建環境：

```powershell
cd E:\LLM_game
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .[dev]
ollama pull gemma4:e4b
ollama pull gemma4:e2b
.\.venv\Scripts\python.exe .\scripts\verify_stack.py --json-attempts 3
```

確認 `gate_summary.overall_status` 為 `pass` 後即可啟動：

```powershell
.\.venv\Scripts\python.exe .\scripts\run_game.py
```

## 常用指令

執行測試：

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

執行 Week 0 驗證：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify_local.ps1
```

執行角色演出測試案例：

```powershell
.\.venv\Scripts\python.exe .\scripts\run_test_suite.py
```

啟動遊戲：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_game.ps1
```

## 專案結構

```text
E:\LLM_game
├── config\
│   └── player_profile.yaml
├── content\
│   ├── characters\
│   │   └── xiaoyu.yaml
│   └── endings\
│       ├── bittersweet_default.md
│       ├── companionate_love.md
│       └── incompatibility.md
├── prompts\
│   ├── state_update_agent.md
│   ├── performance_principles.md
│   ├── state_templates.py
│   └── xiaoyu\
│       ├── few_shots.yaml
│       ├── identity.md
│       └── test_cases.yaml
├── scripts\
│   ├── run_game.py
│   ├── run_test_suite.py
│   ├── start_game.ps1
│   ├── verify_local.ps1
│   └── verify_stack.py
├── src\
│   ├── agents\
│   ├── endings\
│   ├── presentation\
│   ├── world\
│   ├── game_loop.py
│   └── stt.py
└── tests\
```

## Runtime Flow

```mermaid
flowchart LR
    A["Player input"] --> B["StateUpdateAgent"]
    B --> C["CharacterState.apply_update"]
    C --> D["CharacterPerformanceAgent"]
    D --> E["CLI presentation"]
    E --> F["TurnRecord JSONL"]
    F --> G{"EndingChecker.should_end?"}
    G -- "no" --> A
    G -- "yes" --> H["Ending scene + summary.json"]
```

## 重要模組

- [src/game_loop.py](src/game_loop.py)：主循環、session 紀錄、結局收束。
- [src/world/state.py](src/world/state.py)：角色狀態、payload schema、狀態更新。
- [src/agents/state_update.py](src/agents/state_update.py)：關係與心情更新 agent。
- [src/agents/performance.py](src/agents/performance.py)：小雨演出 agent。
- [src/endings/determiner.py](src/endings/determiner.py)：結局判定。
- [scripts/verify_stack.py](scripts/verify_stack.py)：Week 0 stack gate。

## 測試狀態

目前本機測試：

```text
21 passed
```

覆蓋重點：

- 關係向量更新與 clipping
- 結局 attractor 判定
- `withdrawal_intent` baseline 與衰減
- State update retry / fallback
- Performance retry / silent fallback
- Ollama `ChatResponse` object parsing
- Session turn log 與 summary 寫入
- Week 0 verification helper functions

## Session 與資料保留

遊戲執行時會寫入：

```text
data/sessions/{session_id}/turns.jsonl
data/sessions/{session_id}/summary.json
data/sessions/{session_id}/audio/
```

依 Locked v1.0，音檔不自動清理。不過這些 runtime session output 預設不納入 GitHub，避免上傳本機遊玩紀錄或音檔。

## 目前限制

- 穩定可 demo 的入口是文字輸入版 CLI。
- STT 模組已存在，但尚未補 reference audio manifest，因此 Whisper WER gate 目前會 skipped。
- `gh` CLI 尚未安裝，這台機器目前不能直接完成 GitHub push / PR flow。
- 尚未設定 GitHub remote。拿到 repository URL 後，需要執行 `git remote add origin <repo-url>`。
- 專案尚未選定 license。若要公開 repo，需要先決定授權方式。

## GitHub 上傳前檢查

目前已準備：

- README 已補完整。
- `.gitignore` 已排除本機虛擬環境、cache、session output、音檔與模型權重。
- 本機可初始化 git repo。
- 測試與 stack verification 指令已整理。

拿到 GitHub repo URL 後可執行：

```powershell
cd E:\LLM_game
git remote add origin <repo-url>
git branch -M main
git push -u origin main
```

如果要用 GitHub CLI 建 repo / 開 PR，需先安裝並登入：

```powershell
winget install --id GitHub.cli
gh auth login
```

## 相關設計文件

- [mvp_engineering_spec.md](mvp_engineering_spec.md)
- [project_overview.md](project_overview.md)
- [character_performance_prompts.md](character_performance_prompts.md)
- [relationship_dynamics_spec.md](relationship_dynamics_spec.md)
- [phase_0a_starter_pack.md](phase_0a_starter_pack.md)

## License

TBD. Public upload 前請先決定授權方式。

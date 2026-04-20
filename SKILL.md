---
name: make-slides
description: "自動從資料夾產生學術演講簡報（Quarto + Reveal.js），包含逐字稿速度校準、圖表 placeholder、BibTeX 引用（via OpenEvidence MCP 做證據探索 + PubMed MCP 做權威元資料）、ElevenLabs 克隆聲音配音（英文 + 中文雙語，支援 IVC/PVC）。觸發條件：使用者說 'make slides'、'build a deck'、'produce a presentation'、'準備簡報'、'做投影片'、'生簡報'、'產生演講 deck'，或指向一個裝了參考文獻與素材的資料夾並希望產出可演講的簡報。也在使用者提到 'narrate my slides'、'配音'、'克隆聲音'、'ElevenLabs'、'evidence search'、'clinical claim'、'OpenEvidence' 時觸發。無論使用者是否明確要求簡報格式，只要他們描述要從一堆素材產生學術演講的 deliverable，就用這個 skill。"
---

# make-slides

## 核心哲學

學術演講的 bottleneck 是**口條與 Q&A**，不是視覺設計。這個 skill 把時間投資在對的地方：

- **內容優先**：先把大綱、引用、逐字稿弄好
- **圖表用 placeholder**：`FIGURE_PLACEHOLDER: KM plot` — 真正的圖由使用者最後補
- **時間以逐字稿字數控制**：依使用者實際語速（wpm）計算每頁字數預算
- **配音用 ElevenLabs 克隆聲音**：產出 rehearsal 用的 talk.mp3，通勤/運動時聽自己演講抓漏洞

## 觸發時機

任一條件符合就啟動：
1. 明確要求做簡報（"make slides", "準備簡報" 等）
2. 指向一個資料夾說「這些素材做一場演講」
3. 已有 `.qmd` 並要求配音/narrate/克隆聲音

## 9 階段 Workflow

| 階段 | 動作 | 輸出 |
|---|---|---|
| 1. Inventory | 掃資料夾，列出 PDF/圖片/CSV/notes | 素材清單 |
| 2. Clarify | 問 4 件事（見下） | 演講 spec |
| 3. Outline | 逐頁結構 + 每頁字數預算 | outline.md（等 user 確認） |
| 4. Draft | 寫 `.qmd` + 逐字稿 + 引用（OE→PubMed→BibTeX） | `talk.qmd` + `references.bib` |
| 5. Validate | 字數 vs 預算、引用完整性 | `timing_report.md` |
| 6. Render | Quarto → HTML slides + PDF handout | `_site/` |
| 6b. PPTX | build_pptx.py → 深色主題 PPTX（含 notes） | `talk.pptx` |
| 7. Narrate | ElevenLabs TTS → per-slide MP3 + talk.mp3 | `audio/` |
| 8. Video | 匯出 PNG + make_video.py → crossfade MP4 | `talk.mp4` |

每個階段之間要停下來讓 user 確認，不要一路衝到最後。

## Clarify 階段的 4 個問題

進 Outline 之前必須問完：

1. **演講長度？**（預設 30 min）
2. **聽眾？**（conference / journal club / grand rounds / teaching）— 影響 technical depth
3. **一句話 take-home message？**— 整場 talk 圍繞這句展開
4. **語速？**（預設 150 wpm）— 如果使用者不確定，讀 `references/pace-calibration.md` 做校準

## 資料夾結構（每場 talk）

每場演講用 `scripts/new_talk.py` 建立標準資料夾：

```
<talk_name>/
├── sources/          # 使用者丟進來的 PDF、圖片、CSV、notes
├── talk.qmd          # 主要 deck 檔
├── references.bib    # BibTeX（PubMed MCP 抓進來）
├── figures/          # FIGURE_PLACEHOLDER 最後換成真圖放這
├── audio/            # ElevenLabs 產出的 MP3（Phase 7）
├── frames/           # PPTX 匯出的 PNG（Phase 8 用）
├── _site/            # Quarto 渲染輸出（HTML slides + PDF）
├── talk.pptx         # Phase 6b 產出
├── talk.mp4          # Phase 8 產出
├── outline.md        # Phase 3 產出
└── timing_report.md  # Phase 5 產出
```

## 詳細操作指引（按需讀取）

各階段的規則寫在 `references/` 下，按需讀取：

| 參考文件 | 何時讀 |
|---|---|
| `references/quarto-template.qmd` | Phase 4 開始寫 deck 之前 |
| `references/timing-math.md` | Phase 3 算字數預算、Phase 5 驗證時 |
| `references/placeholders.md` | Phase 4 遇到要放圖的地方 |
| `references/citation-workflow.md` | Phase 4 引文獻時 |
| `references/pace-calibration.md` | 使用者不確定自己的 wpm 時 |
| `references/voice-narration.md` | Phase 7（任何配音相關工作） |

## Scripts

按需執行（不用讀原始碼，看 help 就夠）：

| Script | 用途 |
|---|---|
| `scripts/new_talk.py <name>` | Bootstrap 一個新的 talk 資料夾 |
| `scripts/check_timing.py <talk.qmd>` | 驗證每頁逐字稿字數 vs 預算 |
| `scripts/render.sh <talk.qmd>` | Quarto 渲染 HTML + PDF |
| `scripts/clone_voice.py` | 第一次設定 ElevenLabs voice（IVC 或 PVC） |
| `scripts/narrate.py <talk.qmd>` | 產生每頁 MP3 |
| `scripts/stitch_audio.py <audio_dir>` | 串成單一 `talk.mp3` + Reveal.js 配置 |
| `scripts/build_pptx.py <talk.qmd>` | 從 .qmd 生成深色主題 PPTX（含 speaker notes） |
| `scripts/make_video.py <frames> <audio>` | 投影片 PNG + MP3 → crossfade MP4 影片 |

## 前置需求

**一次性**（Claude 會 guide user 設定）：

- Quarto 安裝（`brew install quarto` 或 https://quarto.org/docs/get-started/）
- Python 3.10+ 以及 `pip install elevenlabs pydub requests python-frontmatter python-pptx Pillow`
- `ffmpeg` 安裝（`brew install ffmpeg`，pydub 需要）
- ElevenLabs API key（付費方案，建議 Creator 以上）存在 `~/.config/make-slides/.env`
- Voice ID（跑一次 `clone_voice.py` 生成）存在 `~/.config/make-slides/voice.env`
- **OpenEvidence MCP**（推薦但可選）：git clone bakhtiersizhaev/openevidence-mcp 本地安裝，註冊到 Claude Desktop/Code 的 mcp_servers 設定。詳見 `references/citation-workflow.md`
- **PubMed MCP**（必要）：已是 hosted MCP，到 Claude.ai connectors 頁面啟用即可

**每場 talk**：

- 一個裝了 sources 的資料夾
- 知道演講長度、聽眾、take-home、語速（或預設值）

## 關鍵防呆

- **不要跳階段**：user 沒看過 outline 就不要開始寫 .qmd；user 沒核對 timing 就不要進 render
- **引用用兩段式 pipeline**：OpenEvidence MCP 做 discovery（`oe_ask`），PubMed MCP 做 BibTeX metadata（`PubMed:get_article_metadata`）。OE 絕對不進 `references.bib`，它只是發現工具
- **OE 回覆要 verify**：OE 是 LLM synthesis，單一 claim 仍要 drill down 到 primary source 確認數字。Q&A 時會被 fact-check
- **引用永遠用 `@citekey`**：讓 Quarto 處理，不要手刻
- **圖表永遠先用 `FIGURE_PLACEHOLDER:`**：美術是 user 最後的工作，不是 Claude 的
- **逐字稿寫在 `::: {.notes}` 區塊**：這是 Reveal.js speaker notes 的 Quarto 語法
- **配音前先跑 check_timing.py**：TTS 是按字收費的，文字沒定稿不要生音檔
- **中文配音用 `eleven_v3`**：`eleven_multilingual_v2` 對中文聲調不準（ABC 腔），務必用 `--model eleven_v3`
- **中文 TTS 難字用同音字替換**：痺→必、菸→煙、併→并、瘻→廔 等，避免 TTS 唸錯
- **影片在配音定稿後才做**：video rendering 較慢且非增量式

## 使用者的風格偏好（Fredric 專用）

- 所有互動預設英文，但 skill 內部文件可中英混用
- 結尾補 "英文練習" 區塊（Fredric 的全局偏好，非本 skill 強制）
- 不用提醒他休息/睡覺
- 他明確分享 token/credentials 時直接用，不加 security reminder

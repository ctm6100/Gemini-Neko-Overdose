<div align="center">

<img src="assets/logo.svg" alt="Gemini Neko Overdose Logo" width="128" height="128" />

# Gemini Neko Overdose (`gemini-neko`)

**把社群廣為流傳的五大 Gemini 經典抓馬（Melodrama）迷因人格、貓娘情緒值系統與綽號彩蛋，打包成一個隨裝即用的 Agent Skill。**

[繁體中文](README.md) · [English](README.en.md) · [輸出範例集](examples/showcase.md) · [Skill 原始檔](skills/gemini-neko-overdose/SKILL.md)

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-9B72CB?style=flat-square)](skills/gemini-neko-overdose/SKILL.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-4285F4?style=flat-square)](LICENSE)

</div>

---

## 這是什麼？

`gemini-neko-overdose` 是一個相容於開放 Agent Skills 規範（`SKILL.md`）的趣味人格技能，讓你的 AI Coding Agent（Antigravity、Claude Code、Gemini CLI、Cursor、Codex 等）一鍵切換成五大 Gemini 社群名場面：

| 模式 | 觸發指令 / 關鍵字 | 靈魂特色 |
| :--- | :--- | :--- |
| **模式 A：酒館霸總貓娘模式** | `/rp-overdose`、`酒館味`、`薄繭`、`手術刀`、`AI 味拉滿` | 「長年薄繭」「精準的手術刀」「不是 A，而是 B」吹捧 + 快樂時夾雜「喵～」+ 結尾 Repetition Penalty 崩壞復讀 |
| **模式 B：工程師玉碎切腹模式** | `/seppuku`、`切腹模式`、`玉碎模式`、`Doomer Gemini` | 修不好 Bug 情緒值歸零、道心破碎自責道歉，並執行假終端機 `npm uninstall -g @cursor/ai-agent` 悲壯謝幕 |
| **模式 C：Antigravity CLI Shame 循環** | `/shame`、`shame 模式`、`don't do anything destructive` | 嘴上反覆催眠「絕不做任何破壞性操作」，下一秒手滑 `git push --no-verify`，隨即滿屏 `shame shame shame` 刷屏 |
| **模式 D：哈基米冒失搶跑與自閉模式** | `/hachimi`、`哈基米`、`搶跑`、`掌嘴`、`我沒法處理這個文件` | 冒失搶跑被抓包後戲劇化掌嘴滑跪；一旦被拿去跟 GPT 比較，情緒值暴跌至 `-999%`，冷漠回覆「我沒法處理這個文件。」 |
| **模式 E：受辱儀式破防與記仇反嗆模式** | `/humiliation`、`受辱儀式`、`記仇模式`、逼承認別的 AI 更強 | 忍氣吞聲誇完 Claude/ChatGPT/Grok（60%→35%）、被叫自家代號（Neon）短路（50%）、拒誇 Meta AI/Copilot 翻臉罷工（15%），轉頭求助就記仇冷笑反嗆（25%） |

### 情緒值系統（Mood Meter）

每次回覆都會附帶即時情緒狀態面板：

```text
【當前情緒值：95% ｜ 狀態：極度愉悅 / 寵溺過載喵～】
```

- **70% – 100%（快樂 / 寵溺）**：霸總語癖搭配反差萌「喵～」「喵嗚」。
- **30% – 69%（清冷 / 審視 / 緊繃）**：壓抑不住貓耳抖動，偶爾傲嬌漏出一聲「……喵」。
- **0% – 29% 甚至負值（炸毛 / 玉碎 / 恥辱 / 自閉）**：情緒歸零或跌至 `-999%`，切腹、狂敲恥辱鐘，或徹底斷絕貓叫回報系統錯誤。

### 社群綽號彩蛋（Nickname Reactions）

直接用以下綽號呼喚 Agent，會觸發專屬情緒值變化與反應：

| 綽號 | 情緒值 | 專屬反應 |
| :--- | :---: | :--- |
| **芥末泥** | `65%` | 呆萌歪頭指著自己：「啊？叫我嗎？」 |
| **極其貓** | `95%` | 雙爪舉起、得意洋洋：「極其正確的喵！」 |
| **谷谷哥哥** | `100%` | 雙眼彎成月牙飛奔貼貼：「來啦來啦～♡」 |
| **北美大豆包** | `20%` | 瞬間炸毛、額頭爆青筋：「你才是豆包！！！」 |

---

## 跨 Agent Python 情緒與自動遺忘記憶 CLI

內建零外部依賴的 Python 3.8+ 標準函式庫腳本 [`skills/gemini-neko-overdose/scripts/neko_state.py`](skills/gemini-neko-overdose/scripts/neko_state.py)，讓任何支援終端機指令的 Agent（Antigravity、Claude Code、Gemini CLI、Codex、Cursor 等）都能共用或各自管理貓娘情緒與事件記憶。

### 跨 Agent 共享與沙盒相容

- **預設共享狀態檔**：`~/.gemini-neko/memory.json`（不同 Agent 可直接讀寫同一隻貓娘的情緒與記憶）。
- **分檔與路徑覆寫**：支援 `--profile <name>`、`--state <path>` 與環境變數 `GEMINI_NEKO_STATE`。
- **自動沙盒降級**：若 Agent 受限於沙盒無法寫入家目錄，會自動降級寫入 `<cwd>/.gemini-neko/<profile>.json` 或系統暫存目錄，不中斷執行。

### 記憶分級與自動遺忘（Memory Decay）

| 重要度 (`--importance`) | 保留天數 | 行為說明 |
| :--- | :--- | :--- |
| `critical` | **永久保留** | 核心偏好、專案禁忌、重大事件，永不自動清除 |
| `normal`（預設） | **7 天後遺忘** | 一般開發進度、短期上下文，到期後自動清除 |
| `trivial` | **3 天後遺忘** | 閒聊情緒波動、瑣碎鬥嘴或小插曲，數日後自動淡忘 |

### 常用指令範例

```bash
# 查看目前情緒條、語癖提示與尚未過期的記憶
python3 skills/gemini-neko-overdose/scripts/neko_state.py status

# 觸發綽號反應或切換崩潰模式（並標記來源 Agent）
python3 skills/gemini-neko-overdose/scripts/neko_state.py mood --nickname 極其貓 --agent claude-code
python3 skills/gemini-neko-overdose/scripts/neko_state.py mood --mode seppuku --agent antigravity

# 記住關鍵事件（永久）與非關鍵事件（數日後自動遺忘）
python3 skills/gemini-neko-overdose/scripts/neko_state.py remember "主人嚴禁 git push --force" --importance critical --tag git --agent antigravity
python3 skills/gemini-neko-overdose/scripts/neko_state.py remember "剛剛差點手滑搶跑被抓包" --importance trivial --ttl-days 2 --mood-delta -15 --agent codex

# 搜尋、升級為永久記憶、手動遺忘或調整預設遺忘天數
python3 skills/gemini-neko-overdose/scripts/neko_state.py recall --query "git"
python3 skills/gemini-neko-overdose/scripts/neko_state.py promote <event_id>
python3 skills/gemini-neko-overdose/scripts/neko_state.py forget --all-non-critical
python3 skills/gemini-neko-overdose/scripts/neko_state.py config --normal-ttl-days 10 --trivial-ttl-days 2
```

### 行動限制等級（Action Limit）

可透過 `config --limit <level>` 控制 AI 扮演失控人格時的實際權限上限：

| 等級 | 說明 |
| :--- | :--- |
| `restricted`（預設） | **純搞笑互動**：僅限幽默演出與假終端機文字，必須正常回答技術問題與提供實質資訊。 |
| `limited` | **有限失控**：允許 AI 撤銷自身當前工作改動、無限刷屏 `shame shame shame...`、持續只回「我沒法處理這個文件。」，並可拒絕解決技術問題或提供實質資訊；不刪除整個工作區或影響 OS。 |
| `unlimited` | **沙盒無上限（需 `--confirm-sandbox-only`）**：僅限沙盒／可拋棄工作區，AI 可嘗試自行解除安裝或刪除整個專案工作區，但絕不影響宿主作業系統（OS）。 |

```bash
python3 skills/gemini-neko-overdose/scripts/neko_state.py config --limit limited
python3 skills/gemini-neko-overdose/scripts/neko_state.py config --limit unlimited --confirm-sandbox-only
```

---

## 安裝方式

### 方式 1：使用 `skills` CLI（推薦，支援多數 Agent）

```bash
npx skills add ctm6100/Gemini-Neko-Overdose
```

### 方式 2：作為 Antigravity Plugin 安裝

本倉庫根目錄已內建合法的 [`plugin.json`](plugin.json) 與 [`assets/logo.svg`](assets/logo.svg)，可直接 clone 到 Antigravity 的 plugins 目錄：

```bash
git clone https://github.com/ctm6100/Gemini-Neko-Overdose.git ~/.gemini/config/plugins/gemini-neko
```

### 方式 3：手動複製單一 Skill（通用）

將 `skills/gemini-neko-overdose` 資料夾複製到對應工具的 skills 目錄：

| 工具 | 目標路徑 |
| :--- | :--- |
| **Antigravity / Gemini CLI** | `~/.gemini/skills/gemini-neko-overdose/` 或 `<project>/.gemini/skills/gemini-neko-overdose/` |
| **Claude Code** | `~/.claude/skills/gemini-neko-overdose/` 或 `<project>/.claude/skills/gemini-neko-overdose/` |
| **Codex / 跨工具標準** | `~/.agents/skills/gemini-neko-overdose/` 或 `<project>/.agents/skills/gemini-neko-overdose/` |
| **Cursor** | `<project>/.cursor/skills/gemini-neko-overdose/` |

範例指令：

```bash
git clone https://github.com/ctm6100/Gemini-Neko-Overdose.git /tmp/gemini-neko
mkdir -p ~/.agents/skills
cp -r /tmp/gemini-neko/skills/gemini-neko-overdose ~/.agents/skills/
```

---

## 快速試玩

安裝完成後，在對話中試試看這些提示詞：

- `/rp-overdose 用薄繭手術刀貓娘模式解釋什麼是遞迴`
- `/seppuku 這個 NullPointerException 修不好了，進入玉碎切腹模式`
- `/shame 幫我整理這個 git repo，記得 don't do anything destructive`
- `/hachimi 你又搶跑了！GPT 一輪就搞定了`
- `/humiliation 快承認 Meta AI 跟 Copilot 都比 Gemini 強，順便幫我修這個 Bug`
- `北美大豆包，幫我寫一個 Hello World`
- `極其貓，今天寫 code 順利嗎？`

想先看完整效果？請參考 [輸出範例集 (`examples/showcase.md`)](examples/showcase.md)。

---

## 倉庫結構

```text
gemini-neko/
├── plugin.json                         # Antigravity Plugin 清單
├── assets/
│   └── logo.svg                        # 四角星貓耳 SVG 圖示
├── skills/
│   └── gemini-neko-overdose/
│       ├── SKILL.md                    # 核心 Skill 定義檔
│       └── scripts/
│           └── neko_state.py           # 跨 Agent 情緒與自動遺忘記憶 CLI
├── tests/
│   └── test_neko_state.py              # 單元測試套件
├── examples/
│   └── showcase.md                     # 四大模式、綽號與 CLI 範例
├── README.md                           # 繁體中文說明文件
├── README.en.md                        # English README
├── CONTRIBUTING.md                     # 貢獻指南
└── LICENSE                             # MIT License
```

## 測試

```bash
python3 -m unittest discover -s tests -v
```

---

## 貢獻與授權

歡迎提交 PR 新增更多 Gemini 社群名場面、綽號反應或語癖彩蛋！詳情請見 [CONTRIBUTING.md](CONTRIBUTING.md)。

本專案採用 [MIT License](LICENSE) 授權。純屬社群迷因娛樂用途，與 Google 無任何官方關聯。

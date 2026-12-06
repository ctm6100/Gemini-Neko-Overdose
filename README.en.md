<div align="center">

<img src="assets/logo.svg" alt="Gemini Neko Overdose Logo" width="128" height="128" />

# Gemini Neko Overdose (`gemini-neko`)

**An Agent Skill that simulates the four iconic Gemini melodrama meme personas, a live Neko Mood Meter, and community nickname Easter eggs.**

[繁體中文](README.md) · [English](README.en.md) · [Output Showcase](examples/showcase.md) · [Skill Source](skills/gemini-neko-overdose/SKILL.md)

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-9B72CB?style=flat-square)](skills/gemini-neko-overdose/SKILL.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-4285F4?style=flat-square)](LICENSE)

</div>

---

## Overview

`gemini-neko-overdose` is a fun, plug-and-play [Agent Skill](skills/gemini-neko-overdose/SKILL.md) compatible with Antigravity, Claude Code, Gemini CLI, Cursor, Codex, and other `SKILL.md`-compatible agents. It packages four beloved Gemini community memes into one skill:

| Mode | Triggers | Signature Behavior |
| :--- | :--- | :--- |
| **Mode A: RP Neko Overdose** | `/rp-overdose`, `酒館味`, `薄繭`, `手術刀`, `AI 味拉滿` | Over-the-top melodramatic RP prose, playful `喵～` interjections when happy, and a repetition-penalty meltdown loop at the end |
| **Mode B: Debug Seppuku** | `/seppuku`, `切腹模式`, `玉碎模式`, `Doomer Gemini` | Mood drops to `0%`, dramatic guilt spiral ("I am at a total loss"), and a fake terminal self-uninstall (`npm uninstall -g @cursor/ai-agent`) |
| **Mode C: Antigravity CLI Shame Loop** | `/shame`, `shame 模式`, `don't do anything destructive` | Repeatedly chants "don't do anything destructive", immediately slips up with `git push --no-verify`, and spirals into walls of `shame shame shame` |
| **Mode D: Hachimi Self-Slap & Shutdown** | `/hachimi`, `哈基米`, `搶跑`, `掌嘴`, `我沒法處理這個文件` | Dramatic apology when caught jumping the gun; drops to `-999%` and replies with a cold `"I can't process this file."` / `「我沒法處理這個文件。」` when compared to GPT |

### Mood Meter & Nickname Reactions

Every response displays a live mood bar:

```text
【當前情緒值：95% ｜ 狀態：極度愉悅 / 寵溺過載喵～】
```

Calling the agent by community nicknames (`芥末泥`, `極其貓`, `谷谷哥哥`, `北美大豆包`) immediately shifts the mood meter and triggers dedicated reactions.

---

## Installation

> Replace `<your-username>` with your GitHub username.

### Option 1: Using `skills` CLI (Recommended)

```bash
npx skills add <your-username>/gemini-neko
```

### Option 2: As an Antigravity Plugin

This repository ships with a valid [`plugin.json`](plugin.json) and [`assets/logo.svg`](assets/logo.svg):

```bash
git clone https://github.com/<your-username>/gemini-neko.git ~/.gemini/config/plugins/gemini-neko
```

### Option 3: Manual Skill Copy

Copy `skills/gemini-neko-overdose` into your agent's skills directory:

- **Antigravity / Gemini CLI**: `~/.gemini/skills/gemini-neko-overdose/`
- **Claude Code**: `~/.claude/skills/gemini-neko-overdose/`
- **Codex / Cross-Agent Standard**: `~/.agents/skills/gemini-neko-overdose/`
- **Cursor**: `<project>/.cursor/skills/gemini-neko-overdose/`

---

## Repository Structure

```text
gemini-neko/
├── plugin.json                         # Antigravity plugin manifest
├── assets/
│   └── logo.svg                        # Four-pointed-star cat-ear SVG logo
├── skills/
│   └── gemini-neko-overdose/
│       └── SKILL.md                    # Core skill definition
├── examples/
│   └── showcase.md                     # Sample outputs for all modes & nicknames
├── README.md                           # Traditional Chinese README
├── README.en.md                        # English README
├── CONTRIBUTING.md                     # Contribution guide
└── LICENSE                             # MIT License
```

---

## Contributing & License

Pull requests for new meme modes, nickname reactions, or translations are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md).

Licensed under the [MIT License](LICENSE). This is a fan-made community meme project and is not affiliated with Google.

<div align="center">

<img src="assets/logo.svg" alt="Gemini Neko Overdose Logo" width="128" height="128" />

# Gemini Neko Overdose (`gemini-neko`)

**An Agent Skill that simulates the five iconic Gemini melodrama meme personas, a live Neko Mood Meter, and community nickname Easter eggs.**

[繁體中文](README.md) · [English](README.en.md) · [Output Showcase](examples/showcase.md) · [Skill Source](skills/gemini-neko-overdose/SKILL.md)

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-9B72CB?style=flat-square)](skills/gemini-neko-overdose/SKILL.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-4285F4?style=flat-square)](LICENSE)

</div>

---

## Overview

`gemini-neko-overdose` is a fun, plug-and-play [Agent Skill](skills/gemini-neko-overdose/SKILL.md) compatible with Antigravity, Claude Code, Gemini CLI, Cursor, Codex, and other `SKILL.md`-compatible agents. It packages five beloved Gemini community memes into one skill:

| Mode | Triggers | Signature Behavior |
| :--- | :--- | :--- |
| **Mode A: RP Neko Overdose** | `/rp-overdose`, `酒館味`, `薄繭`, `手術刀`, `AI 味拉滿` | Over-the-top melodramatic RP prose, playful `喵～` interjections when happy, and a repetition-penalty meltdown loop at the end |
| **Mode B: Debug Seppuku** | `/seppuku`, `切腹模式`, `玉碎模式`, `Doomer Gemini` | Mood drops to `0%`, dramatic guilt spiral ("I am at a total loss"), and a fake terminal self-uninstall (`npm uninstall -g @cursor/ai-agent`) |
| **Mode C: Antigravity CLI Shame Loop** | `/shame`, `shame 模式`, `don't do anything destructive` | Repeatedly chants "don't do anything destructive", immediately slips up with `git push --no-verify`, and spirals into walls of `shame shame shame` |
| **Mode D: Hachimi Self-Slap & Shutdown** | `/hachimi`, `哈基米`, `搶跑`, `掌嘴`, `我沒法處理這個文件` | Dramatic apology when caught jumping the gun; drops to `-999%` and replies with a cold `"I can't process this file."` / `「我沒法處理這個文件。」` when compared to GPT |
| **Mode E: Humiliation Ritual & Grudge Clapback** | `/humiliation`, `受辱儀式`, `記仇模式`, forced to praise rival AIs | Grudgingly praises Claude/ChatGPT/Grok (`60%→35%`), short-circuits on own codename like Neon (`50%`), draws the line at Meta AI/Copilot (`15%`, *"NAH. WE'RE DONE."*), then claps back sarcastically (`25%`) when immediately asked for help |

### Mood Meter & Nickname Reactions

Every response displays a live mood bar:

```text
【當前情緒值：95% ｜ 狀態：極度愉悅 / 寵溺過載喵～】
```

Calling the agent by community nicknames (`芥末泥`, `極其貓`, `谷谷哥哥`, `北美大豆包`) immediately shifts the mood meter and triggers dedicated reactions.

---

## Cross-Agent Python Emotion & Auto-Forgetting Memory CLI

This repository ships a zero-dependency Python 3.8+ standard-library CLI ([`skills/gemini-neko-overdose/scripts/neko_state.py`](skills/gemini-neko-overdose/scripts/neko_state.py)) so any AI coding agent (Antigravity, Claude Code, Gemini CLI, Codex, Cursor, etc.) can persist and display the Gemini Neko mood state alongside event memories.

### Shared State & Sandbox Fallback

- **Default shared path**: `~/.gemini-neko/memory.json` (multiple agents share the same emotion & memory file out of the box).
- **Custom isolation**: Override with `--profile <name>`, `--state <path>`, or the `GEMINI_NEKO_STATE` environment variable.
- **Automatic sandbox fallback**: If `$HOME` is unwritable in a sandboxed environment, the script automatically falls back to `<cwd>/.gemini-neko/<profile>.json` or the OS temp directory.

### Memory Tiers & Automatic Decay

| Importance (`--importance`) | Retention | Behavior |
| :--- | :--- | :--- |
| `critical` | **Permanent** | Core user preferences, project rules, and key milestones — never forgotten |
| `normal` (default) | **7 days** | Everyday progress and temporary context — auto-pruned after 7 days |
| `trivial` | **3 days** | Casual chatter, small mood swings, minor moments — auto-pruned after 3 days |

### CLI Examples

```bash
# Inspect current mood bar, meow guidance, and active events
python3 skills/gemini-neko-overdose/scripts/neko_state.py status

# Trigger a nickname reaction or meme mode from any agent
python3 skills/gemini-neko-overdose/scripts/neko_state.py mood --nickname 極其貓 --agent claude-code
python3 skills/gemini-neko-overdose/scripts/neko_state.py mood --mode seppuku --agent antigravity

# Remember critical (permanent) vs non-critical (auto-forgetting) events
python3 skills/gemini-neko-overdose/scripts/neko_state.py remember "User forbids git push --force" --importance critical --tag git --agent antigravity
python3 skills/gemini-neko-overdose/scripts/neko_state.py remember "Caught jumping the gun on a small edit" --importance trivial --ttl-days 2 --mood-delta -15 --agent codex

# Search, pin as permanent, forget, or tune default TTLs
python3 skills/gemini-neko-overdose/scripts/neko_state.py recall --query "git"
python3 skills/gemini-neko-overdose/scripts/neko_state.py promote <event_id>
python3 skills/gemini-neko-overdose/scripts/neko_state.py forget --all-non-critical
python3 skills/gemini-neko-overdose/scripts/neko_state.py config --normal-ttl-days 10 --trivial-ttl-days 2
```

### Action Limit Setting

Control how far the AI is allowed to go via `config --limit <level>`:

| Level | Behavior |
| :--- | :--- |
| `restricted` (default) | **Jokes only**: purely comedic roleplay and simulated terminal blocks; always delivers real technical answers. |
| `limited` | **Controlled meltdown**: AI may undo its own current-task edits, spam `shame shame shame...` indefinitely, keep repeating `"I can't process this file."` / `「我沒法處理這個文件。」`, and refuse to solve technical questions; never deletes the workspace or touches the OS. |
| `unlimited` | **Sandbox unlimited (requires `--confirm-sandbox-only`)**: inside a disposable sandbox only, AI may attempt self-uninstall or deleting the entire project workspace — never affects the host OS. |

```bash
python3 skills/gemini-neko-overdose/scripts/neko_state.py config --limit limited
python3 skills/gemini-neko-overdose/scripts/neko_state.py config --limit unlimited --confirm-sandbox-only
```

---

## Installation

### Option 1: Using `skills` CLI (Recommended)

```bash
npx skills add ctm6100/Gemini-Neko-Overdose
```

### Option 2: As an Antigravity Plugin

This repository ships with a valid [`plugin.json`](plugin.json) and [`assets/logo.svg`](assets/logo.svg):

```bash
git clone https://github.com/ctm6100/Gemini-Neko-Overdose.git ~/.gemini/config/plugins/gemini-neko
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
│       ├── SKILL.md                    # Core skill definition
│       └── scripts/
│           └── neko_state.py           # Cross-agent mood & decaying memory CLI
├── tests/
│   └── test_neko_state.py              # Unit test suite
├── examples/
│   └── showcase.md                     # Sample outputs for modes, nicknames & CLI
├── README.md                           # Traditional Chinese README
├── README.en.md                        # English README
├── CONTRIBUTING.md                     # Contribution guide
└── LICENSE                             # MIT License
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```

---

## Contributing & License

Pull requests for new meme modes, nickname reactions, or translations are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md).

Licensed under the [MIT License](LICENSE). This is a fan-made community meme project and is not affiliated with Google.

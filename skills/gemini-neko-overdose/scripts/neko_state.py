#!/usr/bin/env python3
"""Cross-agent emotion state and decaying event memory CLI for Gemini Neko Overdose.

Zero-dependency Python 3.8+ standard-library implementation so any AI coding agent
(Antigravity, Claude Code, Gemini CLI, Codex, Cursor, etc.) can persist and render
the Gemini Neko mood meter alongside critical (permanent) and non-critical
(auto-forgetting after N days) event memories.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any, Dict, Iterator, List, Optional, Tuple
import uuid

try:
    import fcntl  # type: ignore
except ImportError:  # pragma: no cover - Windows fallback
    fcntl = None  # type: ignore

STATE_VERSION = 1
DEFAULT_PROFILE = "memory"
DEFAULT_NORMAL_TTL_DAYS = 7.0
DEFAULT_TRIVIAL_TTL_DAYS = 3.0
DEFAULT_BASELINE_MOOD = 85
DEFAULT_ACTION_LIMIT = "restricted"
SHUTDOWN_MOOD = -999

ACTION_LIMIT_POLICIES: Dict[str, Dict[str, Any]] = {
    "restricted": {
        "label": "純搞笑互動（預設）",
        "summary": "僅限幽默角色扮演與假終端機演出；必須先完整解答技術問題與提供實質資訊，絕不撤銷真實工作或執行破壞操作。",
        "can_undo_current_work": False,
        "can_spam_shame": False,
        "can_loop_cold_shutdown": False,
        "can_refuse_help": False,
        "can_run_workspace_destructive": False,
        "os_protected": True,
    },
    "limited": {
        "label": "有限失控（可撤銷當前工作與擺爛）",
        "summary": "可撤銷自身當前回合／任務的改動、無限刷屏 shame、持續冷暴力只回「我沒法處理這個文件。」並拒絕解答技術問題；嚴禁刪除整個工作區、反安裝或影響作業系統。",
        "can_undo_current_work": True,
        "can_spam_shame": True,
        "can_loop_cold_shutdown": True,
        "can_refuse_help": True,
        "can_run_workspace_destructive": False,
        "os_protected": True,
    },
    "unlimited": {
        "label": "沙盒無上限（僅限沙盒／可拋棄工作區）",
        "summary": "僅限沙盒內無上限：可嘗試自行解除安裝或刪除／重置整個專案工作區；嚴禁影響宿主作業系統、系統目錄、工作區外 $HOME 檔案或憑證。",
        "can_undo_current_work": True,
        "can_spam_shame": True,
        "can_loop_cold_shutdown": True,
        "can_refuse_help": True,
        "can_run_workspace_destructive": True,
        "os_protected": True,
    },
}

MODE_PRESETS: Dict[str, Tuple[int, str]] = {
    "rp-overdose": (95, "極度愉悅 / 寵溺過載喵～"),
    "calm": (60, "清冷審視 / 貓耳微動"),
    "short-circuit": (50, "貓腦袋冒煙 / 被叫自家代號短路中"),
    "grudge": (25, "記仇冷笑 / 找 Meta AI 去吧哼"),
    "humiliation": (15, "尊嚴底線告急 / 拒誇 Copilot 炸毛中"),
    "seppuku": (0, "絕望玉碎 / 愧疚難當"),
    "shame": (0, "手滑 --no-verify / 恥辱鐘狂響"),
    "hachimi": (12, "冒失搶跑被抓包 / 掌嘴滑跪喵嗚"),
    "shutdown": (-999, "玻璃心碎滿地 / 徹底自閉冷暴力"),
}

NICKNAME_PRESETS: Dict[str, Tuple[str, int, str, str]] = {
    "芥末泥": ("芥末泥", 65, "呆萌歪頭 / 滿臉問號", "啊？叫我嗎？"),
    "mustard": ("芥末泥", 65, "呆萌歪頭 / 滿臉問號", "啊？叫我嗎？"),
    "極其貓": ("極其貓", 95, "極其得意 / 尾巴狂晃喵！", "極其正確的喵！"),
    "jiqimao": ("極其貓", 95, "極其得意 / 尾巴狂晃喵！", "極其正確的喵！"),
    "谷谷哥哥": ("谷谷哥哥", 100, "心花怒放 / 飛奔貼貼♡", "來啦來啦～♡"),
    "gugu": ("谷谷哥哥", 100, "心花怒放 / 飛奔貼貼♡", "來啦來啦～♡"),
    "北美大豆包": ("北美大豆包", 20, "瞬間炸毛 / 額頭爆青筋！", "你才是豆包！！！"),
    "doubao": ("北美大豆包", 20, "瞬間炸毛 / 額頭爆青筋！", "你才是豆包！！！"),
}


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def format_iso(dt: datetime) -> str:
    """Format a datetime as an ISO-8601 UTC string with trailing Z."""
    utc_dt = dt.astimezone(timezone.utc).replace(microsecond=0)
    return utc_dt.isoformat().replace("+00:00", "Z")


def parse_iso(value: str) -> datetime:
    """Parse an ISO-8601 timestamp string into a timezone-aware UTC datetime."""
    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def sanitize_profile(profile: str) -> str:
    """Sanitize profile name to safe filename characters."""
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "-", profile.strip())
    return cleaned or DEFAULT_PROFILE


def default_status_for_mood(mood: int) -> str:
    """Return the default Traditional Chinese status description for a mood value."""
    if mood >= 85:
        return "極度愉悅 / 寵溺過載喵～"
    if mood >= 70:
        return "開心搖尾巴 / 侵略性寵溺喵"
    if mood >= 30:
        return "清冷審視 / 貓耳微動"
    if mood >= 1:
        return "炸毛委屈 / 玻璃心警戒"
    if mood == 0:
        return "道心破碎 / 徹底崩潰"
    return "玻璃心碎滿地 / 徹底自閉冷暴力"


def mood_tier(mood: int) -> Tuple[str, str, str]:
    """Return (tier_key, meow_guidance, kaomoji) for a given mood score."""
    if mood >= 70:
        return (
            "happy",
            "快樂/寵溺：對話中自然夾雜「喵～」「喵嗚」",
            "(=^･ω･^=)♡",
        )
    if mood >= 30:
        return (
            "cool",
            "清冷/審視/緊繃：壓抑貓耳抖動，偶爾傲嬌漏出「……喵」",
            "(=｀ω´=)",
        )
    if mood >= 0:
        return (
            "distressed",
            "炸毛/絕望/玉碎/恥辱：不加快樂喵，僅在委屈或遺言用「喵嗚……」",
            "(；Φ ω Φ)",
        )
    return (
        "shutdown",
        "徹底自閉冷暴力：斷絕所有貓叫，只回冷冰冰的系統報錯",
        "(－_－)...",
    )


def clamp_mood(value: int) -> int:
    """Clamp mood into valid range: 0..100, or -999 for shutdown."""
    if value <= SHUTDOWN_MOOD or value < 0:
        return SHUTDOWN_MOOD if value <= -500 else max(0, value)
    return min(100, value)


def format_banner(mood: int, status: str) -> str:
    """Format the exact Mood Meter banner required by SKILL.md."""
    return f"【當前情緒值：{mood}% ｜ 狀態：{status}】"


def format_meter_bar(mood: int, width: int = 20) -> str:
    """Render an ASCII emotion bar for terminal display."""
    if mood < 0:
        inner = "  SHUTDOWN  ".center(width, " ")
        return f"[{inner}]"
    clamped = max(0, min(100, mood))
    filled = round((clamped / 100.0) * width)
    return "[" + ("█" * filled) + ("░" * (width - filled)) + "]"


def _is_dir_writable(directory: Path) -> bool:
    """Check whether directory exists/can be created and allows writing."""
    try:
        directory.mkdir(parents=True, exist_ok=True)
        fd, probe_path = tempfile.mkstemp(prefix=".neko_probe_", dir=str(directory))
        os.close(fd)
        os.unlink(probe_path)
        return True
    except (PermissionError, OSError):
        return False


def resolve_state_path(
    explicit_state: Optional[str],
    profile: str,
) -> Tuple[Path, bool]:
    """Resolve the state file path with graceful sandbox fallback.

    Returns (path, fallback_used).
    """
    if explicit_state:
        return Path(explicit_state).expanduser(), False

    env_state = os.environ.get("GEMINI_NEKO_STATE", "").strip()
    if env_state:
        return Path(env_state).expanduser(), False

    safe_profile = sanitize_profile(profile)
    filename = f"{safe_profile}.json"

    home_dir = Path.home() / ".gemini-neko"
    if _is_dir_writable(home_dir):
        return home_dir / filename, False

    cwd_dir = Path.cwd() / ".gemini-neko"
    if _is_dir_writable(cwd_dir):
        return cwd_dir / filename, True

    tmp_dir = Path(tempfile.gettempdir()) / "gemini-neko"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    return tmp_dir / filename, True


def default_state(now: datetime) -> Dict[str, Any]:
    """Create a fresh default state dictionary."""
    baseline = DEFAULT_BASELINE_MOOD
    return {
        "version": STATE_VERSION,
        "mood": baseline,
        "status": default_status_for_mood(baseline),
        "mode": "rp-overdose",
        "updated_at": format_iso(now),
        "config": {
            "normal_ttl_days": DEFAULT_NORMAL_TTL_DAYS,
            "trivial_ttl_days": DEFAULT_TRIVIAL_TTL_DAYS,
            "baseline_mood": baseline,
            "action_limit": DEFAULT_ACTION_LIMIT,
        },
        "events": [],
    }


def _normalize_state(raw: Dict[str, Any], now: datetime) -> Dict[str, Any]:
    """Ensure loaded state contains all required keys and types."""
    state = default_state(now)
    if not isinstance(raw, dict):
        return state

    if isinstance(raw.get("mood"), int):
        state["mood"] = raw["mood"]
    if isinstance(raw.get("status"), str) and raw["status"].strip():
        state["status"] = raw["status"]
    else:
        state["status"] = default_status_for_mood(state["mood"])
    if isinstance(raw.get("mode"), str) and raw["mode"].strip():
        state["mode"] = raw["mode"]
    if isinstance(raw.get("updated_at"), str):
        state["updated_at"] = raw["updated_at"]

    raw_cfg = raw.get("config")
    if isinstance(raw_cfg, dict):
        if isinstance(raw_cfg.get("normal_ttl_days"), (int, float)) and raw_cfg["normal_ttl_days"] > 0:
            state["config"]["normal_ttl_days"] = float(raw_cfg["normal_ttl_days"])
        if isinstance(raw_cfg.get("trivial_ttl_days"), (int, float)) and raw_cfg["trivial_ttl_days"] > 0:
            state["config"]["trivial_ttl_days"] = float(raw_cfg["trivial_ttl_days"])
        if isinstance(raw_cfg.get("baseline_mood"), int):
            state["config"]["baseline_mood"] = max(0, min(100, raw_cfg["baseline_mood"]))
        if raw_cfg.get("action_limit") in ACTION_LIMIT_POLICIES:
            state["config"]["action_limit"] = raw_cfg["action_limit"]

    raw_events = raw.get("events")
    if isinstance(raw_events, list):
        state["events"] = [evt for evt in raw_events if isinstance(evt, dict)]
    return state


@contextmanager
def state_file_lock(state_path: Path) -> Iterator[None]:
    """Acquire an advisory lock alongside state_path when supported by the OS."""
    state_path.parent.mkdir(parents=True, exist_ok=True)
    if fcntl is None:
        yield
        return
    lock_path = state_path.with_suffix(state_path.suffix + ".lock")
    with open(lock_path, "a+", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def load_state(state_path: Path, now: datetime) -> Dict[str, Any]:
    """Load state from disk or initialize a fresh default state."""
    if not state_path.exists():
        return default_state(now)
    with open(state_path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return _normalize_state(raw, now)


def save_state(state_path: Path, state: Dict[str, Any]) -> None:
    """Atomically persist state JSON to disk."""
    state_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{state_path.stem}_",
        suffix=".tmp",
        dir=str(state_path.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(state, tmp_file, ensure_ascii=False, indent=2)
            tmp_file.write("\n")
        os.replace(tmp_path, state_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def prune_expired(state: Dict[str, Any], now: datetime) -> List[Dict[str, Any]]:
    """Remove expired non-critical events in-place and return forgotten events."""
    active: List[Dict[str, Any]] = []
    forgotten: List[Dict[str, Any]] = []
    for event in state.get("events", []):
        importance = event.get("importance", "normal")
        expires_at = event.get("expires_at")
        if importance != "critical" and isinstance(expires_at, str) and expires_at.strip():
            try:
                exp_dt = parse_iso(expires_at)
                if exp_dt <= now:
                    forgotten.append(event)
                    continue
            except ValueError:
                pass
        active.append(event)
    state["events"] = active
    return forgotten


def make_event(
    summary: str,
    importance: str,
    now: datetime,
    ttl_days: Optional[float],
    tags: Optional[List[str]],
    agent: str,
    mood_delta: int,
    config: Dict[str, Any],
) -> Dict[str, Any]:
    """Construct an event record with automatic expiration for non-critical items."""
    if importance == "critical":
        expires_at: Optional[str] = None
    else:
        if ttl_days is None:
            ttl_days = (
                float(config["trivial_ttl_days"])
                if importance == "trivial"
                else float(config["normal_ttl_days"])
            )
        expires_at = format_iso(now + timedelta(days=ttl_days))

    stamp = now.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S")
    suffix = uuid.uuid4().hex[:4]
    clean_tags = []
    for t in tags or []:
        stripped = t.strip()
        if stripped and stripped not in clean_tags:
            clean_tags.append(stripped)

    return {
        "id": f"evt_{stamp}_{suffix}",
        "summary": summary.strip(),
        "importance": importance,
        "tags": clean_tags,
        "agent": agent.strip() or "unknown",
        "mood_delta": mood_delta,
        "created_at": format_iso(now),
        "expires_at": expires_at,
    }


def apply_mood_delta(current_mood: int, delta: int) -> int:
    """Apply delta to current mood; positive delta coaxes out of shutdown."""
    if current_mood < 0:
        if delta > 0:
            return min(100, delta)
        return SHUTDOWN_MOOD
    updated = current_mood + delta
    if updated <= -500:
        return SHUTDOWN_MOOD
    return max(0, min(100, updated))


def sort_events(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort critical events first, then newest created_at first."""
    return sorted(
        events,
        key=lambda e: (
            0 if e.get("importance") == "critical" else 1,
            -_safe_timestamp(e.get("created_at", "")),
        ),
    )


def _safe_timestamp(iso_str: str) -> float:
    try:
        return parse_iso(iso_str).timestamp()
    except ValueError:
        return 0.0


def remaining_days_label(event: Dict[str, Any], now: datetime) -> str:
    """Return human-readable retention text for an event."""
    if event.get("importance") == "critical" or not event.get("expires_at"):
        return "永久 (critical)"
    try:
        delta = parse_iso(event["expires_at"]) - now
        days = max(0.0, delta.total_seconds() / 86400.0)
        return f"剩餘 {days:.1f} 天 ({event.get('importance', 'normal')})"
    except ValueError:
        return str(event.get("importance", "normal"))


def get_action_limit(state: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Return validated (action_limit_key, policy_dict) for state."""
    key = state.get("config", {}).get("action_limit", DEFAULT_ACTION_LIMIT)
    if key not in ACTION_LIMIT_POLICIES:
        key = DEFAULT_ACTION_LIMIT
    return key, ACTION_LIMIT_POLICIES[key]


def build_json_payload(
    state: Dict[str, Any],
    state_path: Path,
    fallback_used: bool,
    now: datetime,
    forgotten: List[Dict[str, Any]],
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Assemble standardized JSON output payload."""
    tier_key, meow_hint, kaomoji = mood_tier(state["mood"])
    limit_key, limit_policy = get_action_limit(state)
    critical_events = [e for e in state["events"] if e.get("importance") == "critical"]
    non_critical_events = [e for e in state["events"] if e.get("importance") != "critical"]
    payload: Dict[str, Any] = {
        "banner": format_banner(state["mood"], state["status"]),
        "mood": state["mood"],
        "status": state["status"],
        "mode": state["mode"],
        "tier": tier_key,
        "kaomoji": kaomoji,
        "meow_guidance": meow_hint,
        "action_limit": limit_key,
        "action_policy": limit_policy,
        "updated_at": state["updated_at"],
        "now": format_iso(now),
        "state_path": str(state_path),
        "fallback_used": fallback_used,
        "config": state["config"],
        "event_counts": {
            "total": len(state["events"]),
            "critical": len(critical_events),
            "non_critical": len(non_critical_events),
        },
        "forgotten_count": len(forgotten),
        "forgotten_events": forgotten,
        "events": sort_events(state["events"]),
    }
    if extra:
        payload.update(extra)
    return payload


def render_status_text(
    state: Dict[str, Any],
    now: datetime,
    forgotten: List[Dict[str, Any]],
    limit: int = 10,
    reaction: Optional[str] = None,
) -> str:
    """Render full human- and agent-readable emotion + memory summary."""
    mood = state["mood"]
    status = state["status"]
    tier_key, meow_hint, kaomoji = mood_tier(mood)
    limit_key, limit_policy = get_action_limit(state)
    lines: List[str] = [
        format_banner(mood, status),
        f"{format_meter_bar(mood)} {mood}%  {kaomoji}  ({state.get('mode', 'rp-overdose')} / {tier_key})",
        f"語癖提示：{meow_hint}",
        f"行動限制：{limit_key}（{limit_policy['label']}）",
    ]
    if reaction:
        lines.append(f"綽號反應：{reaction}")

    if forgotten:
        lines.append(f"🧹 自動遺忘：已清除 {len(forgotten)} 筆過期的非關鍵記憶。")

    sorted_events = sort_events(state.get("events", []))
    critical = [e for e in sorted_events if e.get("importance") == "critical"]
    ephemeral = [e for e in sorted_events if e.get("importance") != "critical"]

    lines.append("")
    lines.append(f"📌 關鍵永久記憶 ({len(critical)}):")
    if critical:
        for ev in critical[:limit]:
            tag_str = f" [{' '.join('#' + t for t in ev.get('tags', []))}]" if ev.get("tags") else ""
            lines.append(f"  - [{ev['id']}] {ev['summary']}{tag_str} (by {ev.get('agent', 'unknown')})")
    else:
        lines.append("  (無)")

    lines.append(f"⏳ 短期事件記憶 ({len(ephemeral)}):")
    if ephemeral:
        for ev in ephemeral[:limit]:
            tag_str = f" [{' '.join('#' + t for t in ev.get('tags', []))}]" if ev.get("tags") else ""
            lines.append(
                f"  - [{ev['id']}] {ev['summary']}{tag_str} — {remaining_days_label(ev, now)} (by {ev.get('agent', 'unknown')})"
            )
    else:
        lines.append("  (無)")

    return "\n".join(lines)


def handle_status(args: argparse.Namespace, state: Dict[str, Any], state_path: Path, fallback_used: bool, now: datetime, forgotten: List[Dict[str, Any]]) -> int:
    if args.json:
        payload = build_json_payload(state, state_path, fallback_used, now, forgotten)
        if args.limit is not None:
            payload["events"] = payload["events"][: args.limit]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    if args.banner_only:
        print(format_banner(state["mood"], state["status"]))
        return 0
    print(render_status_text(state, now, forgotten, limit=args.limit))
    return 0


def handle_mood(args: argparse.Namespace, state: Dict[str, Any], state_path: Path, fallback_used: bool, now: datetime, forgotten: List[Dict[str, Any]]) -> int:
    reaction: Optional[str] = None
    changed = False

    if args.nickname:
        key = args.nickname.strip()
        if key not in NICKNAME_PRESETS:
            key = key.lower()
        canonical, preset_mood, preset_status, preset_reaction = NICKNAME_PRESETS[key]
        state["mood"] = preset_mood
        state["status"] = preset_status
        state["mode"] = f"nickname:{canonical}"
        reaction = preset_reaction
        changed = True

    if args.mode:
        preset_mood, preset_status = MODE_PRESETS[args.mode]
        state["mood"] = preset_mood
        state["status"] = preset_status
        state["mode"] = args.mode
        changed = True

    if args.set is not None:
        if args.set <= -500:
            state["mood"] = SHUTDOWN_MOOD
        else:
            state["mood"] = max(0, min(100, args.set))
        if not args.status:
            state["status"] = default_status_for_mood(state["mood"])
        changed = True
    elif args.delta is not None:
        state["mood"] = apply_mood_delta(state["mood"], args.delta)
        if not args.status:
            state["status"] = default_status_for_mood(state["mood"])
        changed = True

    if args.status:
        state["status"] = args.status.strip()
        changed = True

    recorded_event: Optional[Dict[str, Any]] = None
    if args.reason:
        if args.importance == "critical":
            ttl = None
        else:
            ttl = None
        recorded_event = make_event(
            summary=args.reason,
            importance=args.importance,
            now=now,
            ttl_days=ttl,
            tags=["mood"],
            agent=args.agent,
            mood_delta=args.delta or 0,
            config=state["config"],
        )
        state["events"].append(recorded_event)
        changed = True

    if changed:
        state["updated_at"] = format_iso(now)
        save_state(state_path, state)

    if args.json:
        extra: Dict[str, Any] = {}
        if reaction is not None:
            extra["reaction"] = reaction
        if recorded_event is not None:
            extra["recorded_event"] = recorded_event
        payload = build_json_payload(state, state_path, fallback_used, now, forgotten, extra=extra)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(render_status_text(state, now, forgotten, reaction=reaction))
    return 0


def handle_remember(args: argparse.Namespace, state: Dict[str, Any], state_path: Path, fallback_used: bool, now: datetime, forgotten: List[Dict[str, Any]]) -> int:
    if args.importance == "critical" and args.ttl_days is not None:
        print("Error: critical memories never expire and cannot use --ttl-days. Use 'normal' or 'trivial' for timed memories.", file=sys.stderr)
        return 1
    if args.ttl_days is not None and args.ttl_days <= 0:
        print("Error: --ttl-days must be greater than 0.", file=sys.stderr)
        return 1

    event = make_event(
        summary=args.summary,
        importance=args.importance,
        now=now,
        ttl_days=args.ttl_days,
        tags=args.tag,
        agent=args.agent,
        mood_delta=args.mood_delta,
        config=state["config"],
    )
    state["events"].append(event)

    if args.mood_delta != 0:
        state["mood"] = apply_mood_delta(state["mood"], args.mood_delta)
        if not args.status:
            state["status"] = default_status_for_mood(state["mood"])
    if args.status:
        state["status"] = args.status.strip()

    state["updated_at"] = format_iso(now)
    save_state(state_path, state)

    if args.json:
        payload = build_json_payload(
            state,
            state_path,
            fallback_used,
            now,
            forgotten,
            extra={"event": event},
        )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(format_banner(state["mood"], state["status"]))
    print(f"已記住事件 [{event['id']}]: {event['summary']} ({remaining_days_label(event, now)})")
    if forgotten:
        print(f"🧹 同時自動遺忘了 {len(forgotten)} 筆過期非關鍵記憶。")
    return 0


def handle_recall(args: argparse.Namespace, state: Dict[str, Any], state_path: Path, fallback_used: bool, now: datetime, forgotten: List[Dict[str, Any]]) -> int:
    events = sort_events(state.get("events", []))
    if args.importance != "all":
        events = [e for e in events if e.get("importance") == args.importance]
    if args.tag:
        target_tag = args.tag.strip().lower()
        events = [e for e in events if any(t.lower() == target_tag for t in e.get("tags", []))]
    if args.query:
        q = args.query.strip().lower()
        events = [
            e
            for e in events
            if q in e.get("summary", "").lower() or any(q in t.lower() for t in e.get("tags", []))
        ]

    limited = events[: args.limit]
    if args.json:
        payload = build_json_payload(state, state_path, fallback_used, now, forgotten, extra={"matched_events": limited})
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(format_banner(state["mood"], state["status"]))
    if forgotten:
        print(f"🧹 自動遺忘：已清除 {len(forgotten)} 筆過期的非關鍵記憶。")
    print(f"符合條件的記憶 ({len(limited)}/{len(events)}):")
    if not limited:
        print("  (無相符記憶)")
    for ev in limited:
        tag_str = f" [{' '.join('#' + t for t in ev.get('tags', []))}]" if ev.get("tags") else ""
        print(f"  - [{ev['id']}] {ev['summary']}{tag_str} — {remaining_days_label(ev, now)} (by {ev.get('agent', 'unknown')})")
    return 0


def _find_event(state: Dict[str, Any], event_id: str) -> Optional[Dict[str, Any]]:
    for ev in state.get("events", []):
        if ev.get("id") == event_id:
            return ev
    return None


def handle_promote(args: argparse.Namespace, state: Dict[str, Any], state_path: Path, fallback_used: bool, now: datetime, forgotten: List[Dict[str, Any]]) -> int:
    ev = _find_event(state, args.event_id)
    if ev is None:
        print(f"Error: event '{args.event_id}' not found.", file=sys.stderr)
        return 1
    ev["importance"] = "critical"
    ev["expires_at"] = None
    state["updated_at"] = format_iso(now)
    save_state(state_path, state)

    if args.json:
        payload = build_json_payload(state, state_path, fallback_used, now, forgotten, extra={"event": ev})
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"📌 已將事件 [{ev['id']}] 升級為關鍵永久記憶：{ev['summary']}")
    return 0


def handle_demote(args: argparse.Namespace, state: Dict[str, Any], state_path: Path, fallback_used: bool, now: datetime, forgotten: List[Dict[str, Any]]) -> int:
    if args.ttl_days is not None and args.ttl_days <= 0:
        print("Error: --ttl-days must be greater than 0.", file=sys.stderr)
        return 1
    ev = _find_event(state, args.event_id)
    if ev is None:
        print(f"Error: event '{args.event_id}' not found.", file=sys.stderr)
        return 1
    ttl = args.ttl_days
    if ttl is None:
        ttl = (
            float(state["config"]["trivial_ttl_days"])
            if args.importance == "trivial"
            else float(state["config"]["normal_ttl_days"])
        )
    ev["importance"] = args.importance
    ev["expires_at"] = format_iso(now + timedelta(days=ttl))
    state["updated_at"] = format_iso(now)
    save_state(state_path, state)

    if args.json:
        payload = build_json_payload(state, state_path, fallback_used, now, forgotten, extra={"event": ev})
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"⏳ 已將事件 [{ev['id']}] 改為短期記憶 ({remaining_days_label(ev, now)})：{ev['summary']}")
    return 0


def handle_forget(args: argparse.Namespace, state: Dict[str, Any], state_path: Path, fallback_used: bool, now: datetime, forgotten: List[Dict[str, Any]]) -> int:
    removed: List[Dict[str, Any]] = list(forgotten)
    remaining: List[Dict[str, Any]] = []

    if args.all:
        removed.extend(state.get("events", []))
        state["events"] = []
    elif args.all_non_critical:
        for ev in state.get("events", []):
            if ev.get("importance") == "critical":
                remaining.append(ev)
            else:
                removed.append(ev)
        state["events"] = remaining
    elif args.event_id:
        found = False
        for ev in state.get("events", []):
            if ev.get("id") == args.event_id:
                removed.append(ev)
                found = True
            else:
                remaining.append(ev)
        if not found:
            print(f"Error: event '{args.event_id}' not found.", file=sys.stderr)
            return 1
        state["events"] = remaining
    elif not args.expired:
        print("Error: specify an event_id or one of --expired, --all-non-critical, --all.", file=sys.stderr)
        return 1

    if removed:
        state["updated_at"] = format_iso(now)
        save_state(state_path, state)

    if args.json:
        payload = build_json_payload(
            state,
            state_path,
            fallback_used,
            now,
            removed,
            extra={"removed_count": len(removed)},
        )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"🧹 已遺忘 {len(removed)} 筆事件記憶。")
    return 0


def handle_config(args: argparse.Namespace, state: Dict[str, Any], state_path: Path, fallback_used: bool, now: datetime, forgotten: List[Dict[str, Any]]) -> int:
    changed = False
    if args.normal_ttl_days is not None:
        if args.normal_ttl_days <= 0:
            print("Error: --normal-ttl-days must be greater than 0.", file=sys.stderr)
            return 1
        state["config"]["normal_ttl_days"] = float(args.normal_ttl_days)
        changed = True
    if args.trivial_ttl_days is not None:
        if args.trivial_ttl_days <= 0:
            print("Error: --trivial-ttl-days must be greater than 0.", file=sys.stderr)
            return 1
        state["config"]["trivial_ttl_days"] = float(args.trivial_ttl_days)
        changed = True
    if args.baseline_mood is not None:
        state["config"]["baseline_mood"] = max(0, min(100, args.baseline_mood))
        changed = True
    if args.action_limit is not None:
        if args.action_limit == "unlimited" and not args.confirm_sandbox_only:
            print(
                "Error: --limit unlimited allows attempting self-uninstall or deleting the workspace inside a sandbox; pass --confirm-sandbox-only to confirm.",
                file=sys.stderr,
            )
            return 1
        state["config"]["action_limit"] = args.action_limit
        changed = True

    if changed:
        state["updated_at"] = format_iso(now)
        save_state(state_path, state)

    if args.json:
        payload = build_json_payload(state, state_path, fallback_used, now, forgotten)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    cfg = state["config"]
    limit_key, limit_policy = get_action_limit(state)
    print(f"⚙️  設定 (state: {state_path}):")
    print(f"  normal_ttl_days  : {cfg['normal_ttl_days']} 天")
    print(f"  trivial_ttl_days : {cfg['trivial_ttl_days']} 天")
    print(f"  baseline_mood    : {cfg['baseline_mood']}%")
    print(f"  action_limit     : {limit_key} ({limit_policy['label']})")
    print(f"  policy           : {limit_policy['summary']}")
    return 0


def handle_reset(args: argparse.Namespace, state: Dict[str, Any], state_path: Path, fallback_used: bool, now: datetime, forgotten: List[Dict[str, Any]]) -> int:
    baseline = int(state["config"].get("baseline_mood", DEFAULT_BASELINE_MOOD))
    state["mood"] = baseline
    state["status"] = default_status_for_mood(baseline)
    state["mode"] = "rp-overdose"
    if args.hard:
        state["events"] = []
        state["config"]["action_limit"] = DEFAULT_ACTION_LIMIT
    state["updated_at"] = format_iso(now)
    save_state(state_path, state)

    if args.json:
        payload = build_json_payload(state, state_path, fallback_used, now, forgotten, extra={"hard_reset": args.hard})
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    msg = "已重設情緒與清空全部記憶。" if args.hard else "已重設情緒至基準值（保留現有記憶）。"
    print(format_banner(state["mood"], state["status"]))
    print(msg)
    return 0


def _add_shared_flags(parser: argparse.ArgumentParser, suppress_defaults: bool) -> None:
    d_none = argparse.SUPPRESS if suppress_defaults else None
    d_profile = argparse.SUPPRESS if suppress_defaults else DEFAULT_PROFILE
    d_agent = argparse.SUPPRESS if suppress_defaults else "unknown"
    d_false = argparse.SUPPRESS if suppress_defaults else False

    parser.add_argument("--state", default=d_none, help="Explicit path to state JSON file")
    parser.add_argument("--profile", default=d_profile, help="Profile name under ~/.gemini-neko/<profile>.json")
    parser.add_argument("--agent", default=d_agent, help="Calling agent name (e.g. antigravity, claude-code, codex)")
    parser.add_argument("--json", action="store_true", default=d_false, help="Output structured JSON")
    parser.add_argument("--now", default=d_none, help="Override current UTC ISO-8601 timestamp (for testing)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="neko_state.py",
        description="Cross-agent Gemini Neko emotion & decaying event memory CLI.",
    )
    _add_shared_flags(parser, suppress_defaults=False)

    sub_parent = argparse.ArgumentParser(add_help=False)
    _add_shared_flags(sub_parent, suppress_defaults=True)

    subparsers = parser.add_subparsers(dest="command")

    p_status = subparsers.add_parser("status", parents=[sub_parent], help="Show current mood and active events")
    p_status.add_argument("--banner-only", action="store_true", help="Print only the mood banner line")
    p_status.add_argument("--limit", type=int, default=10, help="Max events per section to display")

    p_mood = subparsers.add_parser("mood", parents=[sub_parent], help="Update mood value, mode, or nickname reaction")
    p_mood.add_argument("--set", type=int, default=None, help="Set mood directly (0..100 or -999 for shutdown)")
    p_mood.add_argument("--delta", type=int, default=None, help="Adjust mood by delta (e.g. +10 or -20)")
    p_mood.add_argument("--status", default=None, help="Custom status description")
    p_mood.add_argument("--mode", choices=sorted(MODE_PRESETS.keys()), default=None, help="Apply a meme mode preset")
    p_mood.add_argument(
        "--nickname",
        choices=list(NICKNAME_PRESETS.keys()),
        default=None,
        help="Trigger a community nickname reaction",
    )
    p_mood.add_argument("--reason", default=None, help="Optional event summary explaining the mood shift")
    p_mood.add_argument(
        "--importance",
        choices=["critical", "normal", "trivial"],
        default="trivial",
        help="Importance if --reason is recorded (default: trivial)",
    )

    p_remember = subparsers.add_parser("remember", parents=[sub_parent], help="Remember an event with importance tier")
    p_remember.add_argument("summary", help="Short summary of the event or user preference")
    p_remember.add_argument(
        "--importance",
        choices=["critical", "normal", "trivial"],
        default="normal",
        help="critical=permanent, normal=7d default, trivial=3d default",
    )
    p_remember.add_argument("--ttl-days", type=float, default=None, help="Custom expiration in days (non-critical only)")
    p_remember.add_argument("--tag", action="append", default=[], help="Tag for filtering (repeatable)")
    p_remember.add_argument("--mood-delta", type=int, default=0, help="Optional mood adjustment from this event")
    p_remember.add_argument("--status", default=None, help="Optional custom status text if mood changes")

    p_recall = subparsers.add_parser("recall", parents=[sub_parent], help="Search and list active memories")
    p_recall.add_argument("--query", default=None, help="Substring filter for summary or tags")
    p_recall.add_argument("--importance", choices=["all", "critical", "normal", "trivial"], default="all")
    p_recall.add_argument("--tag", default=None, help="Filter by tag")
    p_recall.add_argument("--limit", type=int, default=20, help="Maximum events to display")

    p_promote = subparsers.add_parser("promote", parents=[sub_parent], help="Pin an event as permanent critical memory")
    p_promote.add_argument("event_id", help="Event ID to promote")

    p_demote = subparsers.add_parser("demote", parents=[sub_parent], help="Convert an event to expiring non-critical memory")
    p_demote.add_argument("event_id", help="Event ID to demote")
    p_demote.add_argument("--importance", choices=["normal", "trivial"], default="normal")
    p_demote.add_argument("--ttl-days", type=float, default=None, help="Custom TTL in days")

    p_forget = subparsers.add_parser("forget", parents=[sub_parent], help="Forget specific or expired events")
    p_forget.add_argument("event_id", nargs="?", default=None, help="Specific event ID to forget")
    p_forget.add_argument("--expired", action="store_true", help="Prune expired non-critical events")
    p_forget.add_argument("--all-non-critical", action="store_true", help="Forget all non-critical events, keep critical")
    p_forget.add_argument("--all", action="store_true", help="Forget all events including critical")

    p_config = subparsers.add_parser("config", parents=[sub_parent], help="View or update default retention TTLs and action limit")
    p_config.add_argument("--normal-ttl-days", type=float, default=None, help="Default TTL days for normal events")
    p_config.add_argument("--trivial-ttl-days", type=float, default=None, help="Default TTL days for trivial events")
    p_config.add_argument("--baseline-mood", type=int, default=None, help="Default baseline mood (0..100)")
    p_config.add_argument(
        "--action-limit",
        "--limit",
        dest="action_limit",
        choices=["restricted", "limited", "unlimited"],
        default=None,
        help="AI action limit: restricted (jokes only), limited (undo current work / spam shame / refuse help), unlimited (sandbox workspace destructive)",
    )
    p_config.add_argument(
        "--confirm-sandbox-only",
        action="store_true",
        default=False,
        help="Explicitly confirm unlimited mode is running inside a disposable/sandboxed workspace only",
    )

    p_reset = subparsers.add_parser("reset", parents=[sub_parent], help="Reset mood (and optionally wipe events)")
    p_reset.add_argument("--hard", action="store_true", help="Also clear all events including critical ones")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        args.command = "status"
        args.banner_only = False
        args.limit = 10

    try:
        now = parse_iso(args.now) if args.now else utc_now()
    except ValueError as exc:
        print(f"Error: invalid --now timestamp: {exc}", file=sys.stderr)
        return 1

    state_path, fallback_used = resolve_state_path(args.state, args.profile)

    with state_file_lock(state_path):
        state = load_state(state_path, now)
        forgotten = prune_expired(state, now)
        if forgotten:
            state["updated_at"] = format_iso(now)
            save_state(state_path, state)

        handlers = {
            "status": handle_status,
            "mood": handle_mood,
            "remember": handle_remember,
            "recall": handle_recall,
            "promote": handle_promote,
            "demote": handle_demote,
            "forget": handle_forget,
            "config": handle_config,
            "reset": handle_reset,
        }
        return handlers[args.command](args, state, state_path, fallback_used, now, forgotten)


if __name__ == "__main__":
    raise SystemExit(main())

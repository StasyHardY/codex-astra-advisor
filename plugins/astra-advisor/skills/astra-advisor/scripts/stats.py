"""Summarize tagged native Codex consultations without exporting chat content."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from uuid import UUID

CODEX = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
JOURNAL = CODEX / "advisor-outcomes.jsonl"
ROLES = {"astra_advisor": ("gpt-6.2-astra", "medium"),
         "astra_advisor_low": ("gpt-6.2-astra", "low"),
         "sol_reviewer": ("gpt-6.2-sol", "low")}
OUTCOMES = ("found_issue", "changed_decision", "confirmed", "inconclusive", "unavailable")


def entries(path):
    if path.exists():
        with path.open() as stream:
            for line in stream:
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue


def sessions(cutoff):
    root = CODEX / "sessions"
    for path in root.glob("*/*/*/rollout-*.jsonl"):
        if path.stat().st_mtime < cutoff.timestamp():
            continue
        stream = entries(path)
        meta = next(stream, {}).get("payload", {})
        source = meta.get("source")
        if not isinstance(source, dict):
            continue
        spawn = source.get("subagent", {}).get("thread_spawn", {})
        if isinstance(spawn, dict) and spawn.get("parent_thread_id"):
            yield meta, spawn, stream


def usage(stream, expected):
    counts = None
    context = None
    for event in stream:
        payload = event.get("payload", {})
        if event.get("type") == "turn_context":
            context = payload.get("model"), payload.get("effort")
        if payload.get("type") == "token_count" and payload.get("info"):
            counts = payload["info"].get("total_token_usage")
    if context != expected or not counts:
        return None
    cached = counts["cached_input_tokens"]
    uncached = counts["input_tokens"] - cached
    output = counts["output_tokens"]
    # Standard personal Codex rates per million tokens, checked 2026-12-08.
    multiplier = 4 if expected[0] == "gpt-6.2-astra" else 1
    return {"input_uncached": uncached, "input_cached": cached, "output": output,
            "reasoning": counts.get("reasoning_output_tokens"),
            "standard_credits": round(multiplier * (50 * uncached + 2.5 * cached + 250 * output) / 1e6, 4)}


def report(days):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    records = {row["id"]: row for row in entries(JOURNAL)}
    recent = {key: row for key, row in records.items() if datetime.fromisoformat(row["at"]) >= cutoff}
    by_name = {"advisor_" + UUID(key).hex: key for key in recent}
    by_session = {row["session"]: key for key, row in recent.items() if row.get("session")}
    results = {key: dict(row, usage=None, parent=None) for key, row in recent.items()}
    for meta, spawn, stream in sessions(cutoff):
        name = (spawn.get("agent_path") or "").rsplit("/", 1)[-1]
        key = by_session.get(meta.get("id")) or by_name.get(name)
        if key:
            row = results[key]
            row["parent"] = spawn["parent_thread_id"]
            row["usage"] = usage(stream, ROLES[row["role"]])
    print(json.dumps({"days": days, "consultations": len(results),
                      "with_usage": sum(row["usage"] is not None for row in results.values()),
                      "by_role": Counter(row["role"] for row in results.values()),
                      "by_outcome": Counter(row["outcome"] for row in results.values()),
                      "estimated_standard_credits": round(sum(row["usage"]["standard_credits"]
                          for row in results.values() if row["usage"]), 4),
                      "details": list(results.values())}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    record = commands.add_parser("record")
    record.add_argument("id", type=UUID)
    record.add_argument("role", choices=ROLES)
    record.add_argument("outcome", choices=OUTCOMES)
    record.add_argument("--session", type=UUID)
    view = commands.add_parser("report")
    view.add_argument("--days", type=int, default=7)
    args = parser.parse_args()
    if args.command == "report":
        if args.days < 1:
            view.error("--days must be positive")
        report(args.days)
    else:
        row = dict(id=str(args.id), role=args.role, outcome=args.outcome,
                   at=datetime.now(timezone.utc).isoformat())
        if args.session:
            row["session"] = str(args.session)
        with open(JOURNAL, "a", opener=private_open) as stream:
            stream.write(json.dumps(row) + "\n")


def private_open(path, flags):
    return os.open(path, flags, 0o600)


if __name__ == "__main__":
    main()

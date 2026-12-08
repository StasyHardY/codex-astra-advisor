"""Append the advisor's rules while preserving existing AGENTS.md content."""
import argparse
import os
from pathlib import Path

START = b"<!-- astra-advisor:begin -->"
END = b"<!-- astra-advisor:end -->"
SOURCE = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="write to this project's AGENTS.md instead")
    parser.add_argument("--with-roles", action="store_true", help="also install the three native agent profiles")
    args = parser.parse_args()
    root = args.project or Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    target = root.expanduser().resolve() / "AGENTS.md"
    rules = (SOURCE / "AGENTS.md").read_bytes().strip()
    if target.is_file():
        existing = target.read_bytes()
    else:
        existing = b""
    marked = existing.count(START) == existing.count(END) == 1 and existing.index(START) < existing.index(END)
    if not marked and (START in existing or END in existing):
        parser.error(f"unexpected advisor markers in {target}; review the existing block")

    profiles = []
    if args.with_roles:
        agents_dir = target.parent / ".codex" / "agents" if args.project else target.parent / "agents"
        for name in ("sol_reviewer.toml", "astra_advisor_low.toml", "astra_advisor.toml"):
            content = (SOURCE / ".codex" / "agents" / name).read_bytes()
            destination = agents_dir / name
            if destination.exists() and destination.read_bytes() != content:
                parser.error(f"existing role differs: {destination}; no files changed")
            profiles.append((destination, content))

    if marked or rules in existing:
        print(f"Advisor rules already present in {target}")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        separator = b"" if not existing or existing.endswith(b"\n\n") else (
            b"\n" if existing.endswith(b"\n") else b"\n\n"
        )
        with target.open("ab") as output:
            output.write(separator + START + b"\n" + rules + b"\n" + END + b"\n")
        print(f"Added advisor rules to {target}")

    for destination, content in profiles:
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as output:
                output.write(content)
            print(f"Installed role {destination}")



if __name__ == "__main__":
    main()

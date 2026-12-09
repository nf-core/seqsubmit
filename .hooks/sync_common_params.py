#!/usr/bin/env python3
"""Copy the common-parameters block from docs/usage.md into the per-mode docs.

The source of truth is the text between the COMMON_PARAMS markers in docs/usage.md.
Edit it there only; this script overwrites the marked blocks in TARGETS.

Usage:
    python3 .hooks/sync_common_params.py           # rewrite targets
    python3 .hooks/sync_common_params.py --check   # exit 1 if any target is out of date
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "usage.md"
TARGETS = [ROOT / "docs" / "usage" / f"{name}.md" for name in ("reads", "assemblies", "genomes", "sags")]

START = "<!-- COMMON_PARAMS:START -->"
END = "<!-- COMMON_PARAMS:END -->"
BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
NOTE = "<!-- Generated from docs/usage.md by .hooks/sync_common_params.py; do not edit here. -->"


def extract_block(text: str, path: Path) -> str:
    match = BLOCK_RE.search(text)
    if not match:
        sys.exit(f"ERROR: {START} ... {END} markers not found in {path}")
    inner = match.group(0)[len(START) : -len(END)].strip()
    return inner


def main() -> int:
    check = "--check" in sys.argv[1:]
    content = extract_block(SOURCE.read_text(), SOURCE)
    replacement = f"{START}\n{NOTE}\n\n{content}\n\n{END}"

    stale = []
    for target in TARGETS:
        text = target.read_text()
        extract_block(text, target)  # fail loudly if markers are missing
        new_text = BLOCK_RE.sub(lambda _: replacement, text, count=1)
        if new_text != text:
            stale.append(target.relative_to(ROOT))
            if not check:
                target.write_text(new_text)

    if stale:
        action = "out of date" if check else "updated"
        print(f"Common parameters {action} in: " + ", ".join(map(str, stale)))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

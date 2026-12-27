#!/usr/bin/env python3
"""Refresh the four example notebooks in the standalone HTML file."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import why


def embedded_page(page):
    files = ("window", "cup", "drums", "seed")
    records = []
    for name in files:
        path = ROOT / "questions" / f"{name}.json"
        why.read(path)
        # Preserve the source JSON and keep user text outside the HTML parser.
        record = path.read_text(encoding="utf-8").strip().replace("<", r"\u003c")
        records.append(f'"{name}": {record}')
    payload = "{\n" + ",\n".join(records) + "\n}"
    assert len(json.loads(payload)) == len(files)
    opening = '<script id="examples" type="application/json">'
    before, rest = page.split(opening)
    _, after = rest.split("</script>", 1)
    return before + opening + "\n" + payload + "\n</script>" + after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the embedded data differs")
    args = parser.parse_args()
    path = ROOT / "index.html"
    page = path.read_text(encoding="utf-8")
    updated = embedded_page(page)
    if args.check:
        if updated != page:
            parser.error("run python3 tools/embed_examples.py to refresh index.html")
    elif updated != page:
        path.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()

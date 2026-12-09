"""Read-only preflight for an explicitly specified UDIM texture delivery."""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

TOKEN = "<UDIM>"
PATTERN = re.compile(r"[A-Za-z0-9_. -]*<UDIM>[A-Za-z0-9_. -]*\.[A-Za-z0-9]+")


def unique_keys(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate manifest key: {key}")
        value[key] = item
    return value


def load_manifest(path):
    manifest = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(manifest, dict) or set(manifest) != {"maps"}:
        raise ValueError("manifest must be an object with one maps field")
    maps = manifest["maps"]
    if not isinstance(maps, dict) or not maps:
        raise ValueError("maps must be a nonempty object")
    patterns = set()
    for pattern, tiles in maps.items():
        if not PATTERN.fullmatch(pattern) or pattern.casefold() in patterns:
            raise ValueError(f"invalid or duplicate map pattern: {pattern}")
        patterns.add(pattern.casefold())
        if (not isinstance(tiles, list) or not tiles
                or any(type(t) is not int or not 1001 <= t <= 9999 for t in tiles)
                or len(set(tiles)) != len(tiles)):
            raise ValueError(f"{pattern}: expected distinct integer tiles from 1001 to 9999")
    return maps


def audit(folder, maps):
    parsers = {}
    for pattern in maps:
        prefix, suffix = pattern.split(TOKEN)
        parsers[pattern] = re.compile(
            re.escape(prefix.casefold()) + r"([0-9]{4})" + re.escape(suffix.casefold())
        )
    found = {pattern: collections.defaultdict(list) for pattern in maps}
    problems = []
    for entry in sorted(folder.iterdir(), key=lambda p: p.name):
        matches = [(p, int(m[1])) for p, rx in parsers.items()
                   if (m := rx.fullmatch(entry.name.casefold()))]
        if len(matches) > 1:
            problems.append({"kind": "ambiguous_file", "file": entry.name,
                             "maps": sorted(p for p, _ in matches)})
            continue
        if matches:
            pattern, tile = matches[0]
            found[pattern][tile].append(entry)
    for pattern, expected in sorted(maps.items()):
        expected = set(expected)
        for tile in sorted(expected | set(found[pattern])):
            entries = found[pattern].get(tile, [])
            info = {"map": pattern, "tile": tile}
            if not entries:
                problems.append({"kind": "missing_tile", **info})
                continue
            if tile not in expected:
                problems.append({"kind": "unexpected_tile", **info,
                                 "files": [p.name for p in entries]})
            if len(entries) > 1:
                problems.append({"kind": "duplicate_tile", **info,
                                 "files": [p.name for p in entries]})
            for entry in entries:
                item = {**info, "file": entry.name}
                if entry.name != pattern.replace(TOKEN, str(tile)):
                    problems.append({"kind": "case_mismatch", **item})
                if entry.is_symlink() or not entry.is_file():
                    problems.append({"kind": "not_regular_file", **item})
                elif entry.stat().st_size == 0:
                    problems.append({"kind": "empty_file", **item})
    return {"ok": not problems, "maps": len(maps),
            "expected_tiles": sum(map(len, maps.values())), "problems": problems}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSON file listing map patterns and expected tiles")
    parser.add_argument("directory", type=Path, help="directory containing the exported texture files")
    args = parser.parse_args(argv)
    try:
        result = audit(args.directory, load_manifest(args.manifest))
    except (OSError, ValueError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=True), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

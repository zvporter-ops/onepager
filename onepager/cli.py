"""Command line: calibrate the counter, count pages, build a guarded one-pager."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import guard, pages, render, spec as spec_mod


def _refuse(reason: str) -> int:
    print(f"REFUSING TO BUILD \u00b7 {reason}")
    return 1


def _cmd_calibrate(args) -> int:
    ok = pages.calibrate()
    print("counter calibrated against forced-break fixtures:", "OK" if ok else "BROKEN")
    return 0 if ok else 1


def _cmd_pages(args) -> int:
    path = Path(args.pdf)
    if not path.is_file():
        print(f"no such file: {path}", file=sys.stderr)
        return 2
    raw = path.read_bytes()
    count = pages.count_pages(raw)
    print(f"{path.name}: {count} page(s), {len(raw):,} bytes")
    if not raw.startswith(b"%PDF-"):
        print("warning: file does not start with %PDF-", file=sys.stderr)
        return 1
    return 0


def _cmd_build(args) -> int:
    spec_path = Path(args.spec)
    if not spec_path.is_file():
        print(f"no such spec: {spec_path}", file=sys.stderr)
        return 2
    spec = json.loads(spec_path.read_text())

    story = spec_mod.build_story(spec)
    text = guard.authored_text(story)

    banned = [(item["pattern"], item.get("reason", "banned claim"))
              for item in spec.get("banned", [])]
    try:
        guard.sweep(text, banned, min_chars=args.min_chars)
        guard.require(text, spec.get("required", []), min_chars=args.min_chars)
    except (guard.BannedClaim, guard.MissingFigure, guard.VacuousCheckError) as exc:
        return _refuse(str(exc))

    try:
        count, size = render.render_onepage(story, args.out, max_pages=args.max_pages)
    except render.RefusedToBuild as exc:
        return _refuse(str(exc))

    print(f"ok {Path(args.out).name}  {count} page  {size:,} bytes")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="onepager",
        description="build documents that refuse to exist unless they fit and can be "
                    "stood behind")
    sub = parser.add_subparsers(dest="command", required=True)

    calibrate = sub.add_parser("calibrate", help="prove the page counter before trusting it")
    calibrate.set_defaults(func=_cmd_calibrate)

    count = sub.add_parser("pages", help="structural page count of an existing PDF")
    count.add_argument("--pdf", required=True)
    count.set_defaults(func=_cmd_pages)

    build = sub.add_parser("build", help="render a JSON spec under the guards")
    build.add_argument("--spec", required=True)
    build.add_argument("--out", required=True)
    build.add_argument("--max-pages", type=int, default=1)
    build.add_argument("--min-chars", type=int, default=400,
                       help="text floor below which a sweep refuses to judge")
    build.set_defaults(func=_cmd_build)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

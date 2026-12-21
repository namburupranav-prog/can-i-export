"""Command line entry point."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from . import core, render

EXAMPLES = """\
examples
  can-i-export 1006 30 20 --to DE     basmati rice to Germany
  can-i-export 0713 20 10 --to US     kabuli chana to the United States
  can-i-export 8481 80 30 --to AE     industrial valves to the UAE
  can-i-export 0409 00 00 --to GB     natural honey to the United Kingdom
  can-i-export --sources              every source and the date it was read
"""


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="can-i-export",
        description=(
            "Give it an ITC(HS) code and a destination country and it lists what an "
            "Indian exporter has to check before quoting: the ITC(HS) export policy, "
            "the policy condition, minimum export price, inspection or certification, "
            "and the questions this tool cannot answer. Every row names its source and "
            "the date it was read."
        ),
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("code", nargs="*", help="ITC(HS) code, e.g. 10063020 or 1006 30 20")
    parser.add_argument("--to", metavar="COUNTRY", help="destination: ISO code (DE, US, AE) or country name")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--sources", action="store_true", help="list the sources and capture dates")
    args = parser.parse_args(argv)

    if args.sources:
        rows, meta, checks, sources_doc, amendments = core.load()
        print(render.render_sources(sources_doc))
        return 0

    if not args.code:
        parser.print_help()
        return 0
    if not args.to:
        parser.error("--to is required: pass a destination country")

    raw = " ".join(args.code)
    try:
        result = core.build(raw, args.to)
    except ValueError as exc:
        print(f"can-i-export: {exc}", file=sys.stderr)
        return 1

    if args.json:
        payload = asdict(result)
        payload["verdict"] = result.verdict
        payload["verdict_note"] = result.verdict_note
        print(json.dumps(payload, indent=2, default=str))
    else:
        print(render.render_text(result))
    return 0

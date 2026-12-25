"""CLI: python -m skinlab collect|refresh|validate|analyze"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from skinlab.live import category_counts
from skinlab.persist import LATEST_GZ_PATH, LATEST_PATH, load_gzip_json, load_latest
from skinlab.pipeline import DEFAULT_EXPORT
from skinlab.ratelimit import RefreshTooSoon
from skinlab.refresh import refresh_live_prices
from skinlab.schema import load_json, validate_research_data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SKINLAB market-intelligence research tools")
    sub = parser.add_subparsers(dest="command", required=True)

    collect = sub.add_parser("collect", help="Refresh live prices and write research_data.json")
    collect.add_argument("--output", type=Path, default=DEFAULT_EXPORT)
    collect.add_argument("--skip-gap-probes", action="store_true")
    collect.add_argument("--force", action="store_true", help="Bypass the client-side refresh interval")

    refresh = sub.add_parser("refresh", help="Update live listing and completed-sale prices")
    refresh.add_argument("--output", type=Path, default=DEFAULT_EXPORT)
    refresh.add_argument("--skip-gap-probes", action="store_true", default=True)
    refresh.add_argument("--probe-gaps", action="store_true")
    refresh.add_argument("--force", action="store_true", help="Bypass the client-side refresh interval")
    refresh.add_argument("--no-research-export", action="store_true")

    validate = sub.add_parser("validate", help="Validate an export against the active schema")
    validate.add_argument("--input", type=Path, default=DEFAULT_EXPORT)

    counts = sub.add_parser("counts", help="Print live snapshot item counts by category")
    counts.add_argument("--input", type=Path, default=LATEST_GZ_PATH)

    args = parser.parse_args(argv)
    if args.command in {"collect", "refresh"}:
        probe_gaps = False
        if args.command == "collect":
            probe_gaps = not args.skip_gap_probes
        else:
            probe_gaps = bool(args.probe_gaps)
        try:
            result = refresh_live_prices(
                research_output=args.output,
                probe_gaps=probe_gaps,
                force=args.force,
                write_research=not getattr(args, "no_research_export", False),
            )
        except RefreshTooSoon as exc:
            print(str(exc), file=sys.stderr)
            return 3
        print(json.dumps(result, indent=2))
        return 0
    if args.command == "validate":
        payload = load_json(args.input)
        errors = validate_research_data(payload)
        if errors:
            print("INVALID")
            for error in errors:
                print(error)
            return 1
        print("VALID")
        print(json.dumps({"schema_version": payload.get("schema_version"), "observations": len(payload.get("observations", []))}))
        return 0
    if args.command == "counts":
        if args.input.exists():
            snapshot = load_gzip_json(args.input) if str(args.input).endswith(".gz") else load_json(args.input)
        elif LATEST_GZ_PATH.exists() or LATEST_PATH.exists():
            snapshot = load_latest()
        else:
            snapshot = None
        if not snapshot:
            print("No live snapshot found", file=sys.stderr)
            return 1
        print(json.dumps(category_counts(snapshot), indent=2))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())

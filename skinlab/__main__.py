"""CLI: python -m skinlab collect|validate|analyze"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from skinlab.pipeline import DEFAULT_EXPORT, write_research_data
from skinlab.schema import load_json, validate_research_data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SKINLAB market-intelligence research tools")
    sub = parser.add_subparsers(dest="command", required=True)

    collect = sub.add_parser("collect", help="Fetch public data and write research_data.json")
    collect.add_argument("--output", type=Path, default=DEFAULT_EXPORT)
    collect.add_argument("--skip-gap-probes", action="store_true")

    validate = sub.add_parser("validate", help="Validate an export against the active schema")
    validate.add_argument("--input", type=Path, default=DEFAULT_EXPORT)

    args = parser.parse_args(argv)
    if args.command == "collect":
        path = write_research_data(args.output, probe_gaps=not args.skip_gap_probes)
        print(f"wrote {path}")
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
    return 2


if __name__ == "__main__":
    sys.exit(main())

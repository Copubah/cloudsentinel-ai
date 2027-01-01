"""Local scenario runner that does not require AWS credentials."""

from __future__ import annotations

import argparse
import json

from cloudsentinel.analyzer import analyze_events
from cloudsentinel.scenarios import SCENARIOS


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a CloudSentinel simulated incident")
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), default="lambda_failure")
    parser.add_argument("--dry-run", action="store_true", help="Show structured evidence without AWS calls")
    args = parser.parse_args()
    scenario = SCENARIOS[args.scenario]
    context = analyze_events(scenario["events"], str(scenario["service"]))
    output = {
        "scenario": args.scenario,
        "analysis_context": context,
        "mode": "dry-run; no AWS calls made" if args.dry_run else "evidence-only local mode",
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()

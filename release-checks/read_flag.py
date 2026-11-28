"""Read the real configuration flag; this smoke demo makes no model calls."""

import argparse
import json
from pathlib import Path

from flagsmith import Flagsmith


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--environment", choices=("Development", "Production"), default="Development"
    )
    args = parser.parse_args()
    settings = json.loads(
        (Path(__file__).resolve().parent.parent / ".local/playground.json").read_text()
    )
    client = Flagsmith(
        environment_key=settings["environments"][args.environment]["key"],
        api_url=settings["api_url"] + "/api/v1/",
    )
    flags = client.get_environment_flags()
    enabled = flags.is_feature_enabled(settings["flag"])
    config = (
        json.loads(flags.get_feature_value(settings["flag"]))
        if enabled
        else {"model": "local-fallback"}
    )
    print(
        json.dumps(
            {
                "environment": args.environment,
                "flag": settings["flag"],
                "enabled": enabled,
                "config": config,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Inspect a CARLA recording file and display metadata.

Shows recording duration, map name, actor lifecycle events, and
optionally saves the full report to a text file.

Usage:
    python scripts/inspect.py -f my_scenario.rec
    python scripts/inspect.py -f my_scenario.rec --show-all
    python scripts/inspect.py -f my_scenario.rec --save report.txt
    python scripts/inspect.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.connection import connect_carla
from src.analysis.inspector import RecordingInspector

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--host",
        default="localhost",
        help="CARLA server host (default: localhost)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=2000,
        help="CARLA server port (default: 2000)",
    )
    parser.add_argument(
        "-f", "--file",
        required=True,
        help="Recording file to inspect",
    )
    parser.add_argument(
        "--show-all",
        action="store_true",
        help="Show detailed frame-by-frame info",
    )
    parser.add_argument(
        "--save",
        metavar="OUTPUT",
        help="Save report to a file",
    )
    parser.add_argument(
        "--list-actors",
        action="store_true",
        help="List all actor IDs created during recording",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    client = connect_carla(host=args.host, port=args.port)
    inspector = RecordingInspector(client=client, filename=args.file)

    if args.save:
        inspector.save_info(args.save, show_all=args.show_all)
        print(f"Report saved to: {args.save}")
        return

    if args.list_actors:
        actor_ids = inspector.list_actor_ids()
        print(f"Actor IDs ({len(actor_ids)} total):")
        for aid in actor_ids:
            print(f"  {aid}")
        return

    # Default: show parsed metadata
    metadata = inspector.get_metadata()

    print(f"\n{'=' * 60}")
    print(f"  Recording: {args.file}")
    print(f"{'=' * 60}")
    print(f"  Map:       {metadata.map_name}")
    print(f"  Duration:  {metadata.duration:.1f} s")
    print(f"  Frames:    {metadata.frame_count}")
    print(f"  Created:   {len(metadata.actors_created)} actors")
    print(f"  Destroyed: {len(metadata.actors_destroyed)} actors")
    print(f"{'=' * 60}")

    if args.show_all:
        print("\n--- Full Report ---\n")
        print(metadata.raw_info)


if __name__ == "__main__":
    main()

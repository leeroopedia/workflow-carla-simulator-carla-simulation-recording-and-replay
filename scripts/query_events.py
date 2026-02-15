#!/usr/bin/env python3
"""
Query collision and blocked-actor events from a CARLA recording.

Extract specific events for automated analysis, filtering by actor
types and blocking thresholds.

Usage:
    python scripts/query_events.py -f my_scenario.rec --collisions
    python scripts/query_events.py -f my_scenario.rec --collisions --type1 vehicle --type2 walker
    python scripts/query_events.py -f my_scenario.rec --blocked --min-time 20
    python scripts/query_events.py -f my_scenario.rec --summary
    python scripts/query_events.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.connection import connect_carla
from src.analysis.event_query import EventQueryEngine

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
        help="Recording file to query",
    )

    # Query modes
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--collisions",
        action="store_true",
        help="Query collision events",
    )
    group.add_argument(
        "--blocked",
        action="store_true",
        help="Query blocked-actor events",
    )
    group.add_argument(
        "--summary",
        action="store_true",
        help="Show a one-line summary of all events",
    )

    # Collision filters
    parser.add_argument(
        "--type1",
        default="any",
        help=(
            "First actor type filter for collisions. "
            "Options: vehicle, walker, hero, traffic_light, other, any "
            "(default: any)"
        ),
    )
    parser.add_argument(
        "--type2",
        default="any",
        help="Second actor type filter for collisions (default: any)",
    )

    # Blocked thresholds
    parser.add_argument(
        "--min-time",
        type=float,
        default=30.0,
        help="Minimum seconds stationary to be 'blocked' (default: 30)",
    )
    parser.add_argument(
        "--min-distance",
        type=float,
        default=10.0,
        help="Minimum distance (cm) threshold for 'stationary' (default: 10)",
    )

    # Output
    parser.add_argument(
        "--raw",
        action="store_true",
        help="Print raw server output instead of parsed results",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    client = connect_carla(host=args.host, port=args.port)
    engine = EventQueryEngine(client=client, filename=args.file)

    if args.summary:
        print(engine.summary())
        return

    if args.collisions:
        if args.raw:
            print(engine.query_collisions_raw(args.type1, args.type2))
        else:
            events = engine.query_collisions(args.type1, args.type2)
            print(f"\nCollision Events ({len(events)} total):")
            print(f"{'Time':>8s}  {'ID1':>6s}  {'Type1':<25s}  {'ID2':>6s}  {'Type2':<25s}")
            print("-" * 80)
            for e in events:
                print(
                    f"{e.time:8.2f}  {e.id1:6d}  {e.type1:<25s}  "
                    f"{e.id2:6d}  {e.type2:<25s}"
                )

    elif args.blocked:
        if args.raw:
            print(engine.query_blocked_raw(args.min_time, args.min_distance))
        else:
            events = engine.query_blocked(args.min_time, args.min_distance)
            print(f"\nBlocked Actor Events ({len(events)} total):")
            print(f"{'Time':>8s}  {'Actor':>6s}  {'Description':<30s}  {'Duration':>10s}")
            print("-" * 65)
            for e in events:
                print(
                    f"{e.time:8.2f}  {e.actor_id:6d}  "
                    f"{e.description:<30s}  {e.duration:10.1f}s"
                )


if __name__ == "__main__":
    main()

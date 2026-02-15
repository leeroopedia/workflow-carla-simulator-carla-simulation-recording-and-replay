#!/usr/bin/env python3
"""
Replay a CARLA recording file with configurable playback options.

Supports adjustable speed, camera following, time offsets, and both
synchronous and fire-and-forget replay modes.

Usage:
    python scripts/replay.py -f my_scenario.rec
    python scripts/replay.py -f my_scenario.rec --follow-ego --speed 2.0
    python scripts/replay.py -f my_scenario.rec --start 10 --duration 30
    python scripts/replay.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.connection import connect_carla
from src.replay.replayer import SimulationReplayer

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
        help="Recording file to replay",
    )
    parser.add_argument(
        "--start",
        type=float,
        default=0.0,
        help="Start time offset in seconds (default: 0)",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=0.0,
        help="Playback duration in seconds (0 = full recording)",
    )
    parser.add_argument(
        "--follow-id",
        type=int,
        default=0,
        help="Actor ID for spectator camera to follow (0 = free)",
    )
    parser.add_argument(
        "--follow-ego",
        action="store_true",
        help="Automatically detect and follow the hero/ego vehicle",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Playback speed multiplier (default: 1.0)",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=20,
        help="Target FPS for synchronous replay (default: 20)",
    )
    parser.add_argument(
        "--no-sync",
        action="store_true",
        help="Fire-and-forget replay (skip synchronous ticking)",
    )
    parser.add_argument(
        "--ignore-hero",
        action="store_true",
        help="Exclude hero vehicles from replay",
    )
    parser.add_argument(
        "--spawn-sensors",
        action="store_true",
        help="Spawn sensors in the replayed world",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    client = connect_carla(host=args.host, port=args.port)
    replayer = SimulationReplayer(client=client, filename=args.file)

    # Determine follow target
    follow_id = args.follow_id
    if args.follow_ego:
        hero_id = replayer.find_hero_id()
        if hero_id is not None:
            follow_id = hero_id

    if args.ignore_hero:
        replayer.set_ignore_hero(True)

    if args.no_sync:
        # Fire-and-forget mode
        replayer.start(
            start_time=args.start,
            duration=args.duration,
            follow_id=follow_id,
            replay_sensors=args.spawn_sensors,
        )
        replayer.set_time_factor(args.speed)
        logger.info(
            "Replay started in async mode. "
            "Use Ctrl+C or the CARLA client to stop."
        )
    else:
        # Synchronous tick-based replay
        replayer.run_synchronized(
            start_time=args.start,
            duration=args.duration,
            follow_id=follow_id,
            time_factor=args.speed,
            fps=args.fps,
        )

    logger.info("Done.")


if __name__ == "__main__":
    main()

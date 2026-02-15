#!/usr/bin/env python3
"""
Record a CARLA simulation session with NPC traffic.

Connects to a running CARLA server, starts recording, spawns configurable
traffic, runs for the specified duration, then stops recording.

Usage:
    python scripts/record.py --output my_scenario.rec --duration 60
    python scripts/record.py --output my_scenario.rec --vehicles 50 --walkers 20
    python scripts/record.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Allow running from the repo root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.connection import connect_carla
from src.recording.recorder import SimulationRecorder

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
        "-o", "--output",
        default="recording.rec",
        help="Output recording filename (default: recording.rec)",
    )
    parser.add_argument(
        "-d", "--duration",
        type=float,
        default=30.0,
        help="Recording duration in seconds (default: 30)",
    )
    parser.add_argument(
        "--vehicles",
        type=int,
        default=30,
        help="Number of NPC vehicles to spawn (default: 30)",
    )
    parser.add_argument(
        "--walkers",
        type=int,
        default=10,
        help="Number of pedestrian walkers to spawn (default: 10)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducibility",
    )
    parser.add_argument(
        "--additional-data",
        action="store_true",
        help="Record extended data (bounding boxes, kinematics)",
    )
    parser.add_argument(
        "--tm-port",
        type=int,
        default=8000,
        help="Traffic Manager port (default: 8000)",
    )
    parser.add_argument(
        "--async",
        dest="asynchronous",
        action="store_true",
        help="Use asynchronous simulation mode",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    client = connect_carla(host=args.host, port=args.port)

    with SimulationRecorder(
        client=client,
        filename=args.output,
        additional_data=args.additional_data,
    ) as recorder:
        recorder.run(
            duration=args.duration,
            num_vehicles=args.vehicles,
            num_walkers=args.walkers,
            tm_port=args.tm_port,
            seed=args.seed,
            synchronous=not args.asynchronous,
        )

    logger.info("Recording complete: %s", args.output)


if __name__ == "__main__":
    main()

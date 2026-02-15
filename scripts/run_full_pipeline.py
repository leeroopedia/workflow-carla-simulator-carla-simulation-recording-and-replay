#!/usr/bin/env python3
"""
Run the complete recording-and-replay pipeline end-to-end.

Executes all seven workflow steps in sequence:
  1. Start recording
  2. Run a traffic scenario
  3. Stop recording
  4. Inspect recording metadata
  5. Replay the recording
  6. Control playback speed
  7. Query recorded events

Usage:
    python scripts/run_full_pipeline.py
    python scripts/run_full_pipeline.py --config config/default.yaml
    python scripts/run_full_pipeline.py --output scenario.rec --duration 60
    python scripts/run_full_pipeline.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.connection import connect_carla
from src.recording.recorder import SimulationRecorder
from src.replay.replayer import SimulationReplayer
from src.analysis.inspector import RecordingInspector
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
        "--host", default="localhost",
        help="CARLA server host (default: localhost)",
    )
    parser.add_argument(
        "--port", type=int, default=2000,
        help="CARLA server port (default: 2000)",
    )
    parser.add_argument(
        "-o", "--output", default="recording.rec",
        help="Recording filename (default: recording.rec)",
    )
    parser.add_argument(
        "-d", "--duration", type=float, default=30.0,
        help="Scenario duration in seconds (default: 30)",
    )
    parser.add_argument(
        "--vehicles", type=int, default=30,
        help="Number of NPC vehicles (default: 30)",
    )
    parser.add_argument(
        "--walkers", type=int, default=10,
        help="Number of pedestrian walkers (default: 10)",
    )
    parser.add_argument(
        "--seed", type=int, default=None,
        help="Random seed for reproducibility",
    )
    parser.add_argument(
        "--replay-speed", type=float, default=2.0,
        help="Playback speed for the replay step (default: 2.0)",
    )
    parser.add_argument(
        "--skip-replay", action="store_true",
        help="Skip the replay step (only record and analyze)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    filename = args.output

    # ── Step 0: Connect ──────────────────────────────────────────────
    logger.info("=" * 60)
    logger.info("CARLA Simulation Recording & Replay Pipeline")
    logger.info("=" * 60)

    client = connect_carla(host=args.host, port=args.port)

    # ── Steps 1–3: Record ────────────────────────────────────────────
    logger.info("─── Phase 1: Recording ───")

    with SimulationRecorder(
        client=client,
        filename=filename,
        additional_data=True,
    ) as recorder:
        recorder.run(
            duration=args.duration,
            num_vehicles=args.vehicles,
            num_walkers=args.walkers,
            seed=args.seed,
        )

    # ── Step 4: Inspect ──────────────────────────────────────────────
    logger.info("─── Phase 2: Inspection ───")

    inspector = RecordingInspector(client=client, filename=filename)
    metadata = inspector.get_metadata()

    print(f"\n  Recording Summary:")
    print(f"    Map:       {metadata.map_name}")
    print(f"    Duration:  {metadata.duration:.1f} s")
    print(f"    Frames:    {metadata.frame_count}")
    print(f"    Actors:    {len(metadata.actors_created)} created, "
          f"{len(metadata.actors_destroyed)} destroyed\n")

    # ── Steps 5–6: Replay ────────────────────────────────────────────
    if not args.skip_replay:
        logger.info("─── Phase 3: Replay ───")

        replayer = SimulationReplayer(client=client, filename=filename)
        hero_id = replayer.find_hero_id()
        follow_id = hero_id if hero_id is not None else 0

        replayer.run_synchronized(
            follow_id=follow_id,
            time_factor=args.replay_speed,
            fps=20,
        )
    else:
        logger.info("Replay skipped (--skip-replay).")

    # ── Step 7: Query Events ─────────────────────────────────────────
    logger.info("─── Phase 4: Event Analysis ───")

    query_engine = EventQueryEngine(client=client, filename=filename)

    collisions = query_engine.query_collisions("a", "a")
    blocked = query_engine.query_blocked(min_time=30.0, min_distance=10.0)

    print(f"\n  Event Analysis:")
    print(f"    Total collisions:  {len(collisions)}")
    if collisions:
        print(f"    First collision:   t={collisions[0].time:.1f}s")
        print(f"    Last collision:    t={collisions[-1].time:.1f}s")
    print(f"    Blocked actors:    {len(blocked)}")
    print()

    logger.info("=" * 60)
    logger.info("Pipeline complete.")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()

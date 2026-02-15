"""
Simulation recorder — start, run, and stop CARLA recording sessions.

Wraps ``carla.Client`` recording methods into a context-manager-friendly
class that ensures the recording is always stopped cleanly.
"""

import logging
import time
from pathlib import Path
from typing import Optional

import carla

from src.utils.traffic import TrafficScenario

logger = logging.getLogger(__name__)


class SimulationRecorder:
    """Record a CARLA simulation session to a binary ``.rec`` file.

    Can be used as a context manager to guarantee ``stop()`` is called::

        with SimulationRecorder(client, "my_recording.rec") as rec:
            rec.run(duration=60)

    Args:
        client: Connected CARLA client.
        filename: Output recording filename (relative or absolute path).
            Files without path separators are saved to the CARLA server's
            default recording directory.
        additional_data: If ``True``, record extended data (bounding boxes,
            vehicle kinematics). Increases file size.
    """

    def __init__(
        self,
        client: carla.Client,
        filename: str = "recording.rec",
        additional_data: bool = False,
    ) -> None:
        self.client = client
        self.filename = filename
        self.additional_data = additional_data
        self._recording = False
        self._traffic: Optional[TrafficScenario] = None

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self) -> "SimulationRecorder":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:  # noqa: ANN001
        self.stop()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start(self) -> str:
        """Begin recording the simulation.

        Returns:
            Status message from the CARLA server.
        """
        logger.info("Starting recording → %s", self.filename)
        status = self.client.start_recorder(self.filename, self.additional_data)
        self._recording = True
        logger.info("Recorder status: %s", status)
        return status

    def stop(self) -> None:
        """Stop the active recording and finalize the file.

        Also cleans up any traffic spawned via :meth:`run`.
        """
        if self._traffic is not None:
            self._traffic.cleanup()
            self._traffic = None

        if self._recording:
            self.client.stop_recorder()
            self._recording = False
            logger.info("Recording stopped — file: %s", self.filename)

    def run(
        self,
        duration: float = 30.0,
        num_vehicles: int = 30,
        num_walkers: int = 10,
        tm_port: int = 8000,
        seed: Optional[int] = None,
        synchronous: bool = True,
        fixed_delta: float = 0.05,
    ) -> None:
        """Run a traffic scenario while recording.

        Spawns NPC traffic, ticks the simulation for *duration* seconds,
        then cleans up the traffic (the recording keeps running until
        :meth:`stop` is called).

        Args:
            duration: How many simulation-seconds to run the scenario.
            num_vehicles: Number of NPC vehicles.
            num_walkers: Number of pedestrian walkers.
            tm_port: Traffic Manager port.
            seed: Random seed for traffic spawning.
            synchronous: Use synchronous simulation mode.
            fixed_delta: Fixed timestep when synchronous (seconds).
        """
        world = self.client.get_world()
        original_settings = world.get_settings()

        try:
            # Configure synchronous mode for deterministic recording
            if synchronous:
                settings = world.get_settings()
                settings.synchronous_mode = True
                settings.fixed_delta_seconds = fixed_delta
                world.apply_settings(settings)

                traffic_manager = self.client.get_trafficmanager(tm_port)
                traffic_manager.set_synchronous_mode(True)

            # Spawn traffic
            self._traffic = TrafficScenario(
                client=self.client,
                num_vehicles=num_vehicles,
                num_walkers=num_walkers,
                tm_port=tm_port,
                seed=seed,
            )
            self._traffic.spawn()

            # Tick the simulation
            num_ticks = int(duration / fixed_delta) if synchronous else 0
            elapsed = 0.0

            logger.info(
                "Running scenario for %.1f s (%s ticks) ...",
                duration,
                num_ticks if synchronous else "async",
            )

            if synchronous:
                for i in range(num_ticks):
                    world.tick()
                    elapsed += fixed_delta
                    if (i + 1) % (num_ticks // 10 or 1) == 0:
                        logger.info(
                            "  Progress: %.0f%% (%.1f s)",
                            100 * (i + 1) / num_ticks,
                            elapsed,
                        )
            else:
                start = time.time()
                while time.time() - start < duration:
                    time.sleep(0.05)

            logger.info("Scenario complete — %.1f s recorded.", elapsed or duration)

        finally:
            # Restore original world settings
            world.apply_settings(original_settings)

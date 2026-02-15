"""
Simulation replayer — replay recordings with speed and camera control.

Wraps ``carla.Client`` replay methods, providing time-factor adjustment,
actor following, and tick-based playback in synchronous mode.
"""

import logging
import time
from typing import Optional

import carla

logger = logging.getLogger(__name__)


class SimulationReplayer:
    """Replay a CARLA recording file with configurable playback options.

    Args:
        client: Connected CARLA client.
        filename: Path to the ``.rec`` recording file.
    """

    def __init__(self, client: carla.Client, filename: str) -> None:
        self.client = client
        self.filename = filename
        self._replaying = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start(
        self,
        start_time: float = 0.0,
        duration: float = 0.0,
        follow_id: int = 0,
        replay_sensors: bool = False,
    ) -> str:
        """Begin replaying the recorded file.

        Args:
            start_time: Seconds offset from the start (negative counts
                from the end).
            duration: Playback duration in seconds (0 = full recording).
            follow_id: Actor ID for the spectator camera to track
                (0 = free camera).
            replay_sensors: Whether to replay sensor data.

        Returns:
            Status message from the CARLA server.
        """
        logger.info(
            "Starting replay of '%s' (start=%.1f s, duration=%.1f s, follow=%d)",
            self.filename,
            start_time,
            duration,
            follow_id,
        )
        status = self.client.replay_file(
            self.filename, start_time, duration, follow_id, replay_sensors
        )
        self._replaying = True
        logger.info("Replay status: %s", status)
        return status

    def stop(self) -> None:
        """Stop the active replay session."""
        if self._replaying:
            self.client.stop_replayer(True)
            self._replaying = False
            logger.info("Replay stopped.")

    def set_time_factor(self, factor: float) -> None:
        """Change playback speed in real-time.

        Args:
            factor: Speed multiplier. ``1.0`` = normal, ``2.0`` = 2x fast,
                ``0.5`` = half speed. Values above 2.0 disable actor
                position interpolation.
        """
        self.client.set_replayer_time_factor(factor)
        logger.info("Playback speed set to %.2fx", factor)

    def set_ignore_hero(self, ignore: bool) -> None:
        """Toggle whether hero vehicles are replayed.

        Args:
            ignore: If ``True``, hero vehicles are excluded from replay.
        """
        self.client.set_replayer_ignore_hero(ignore)

    def set_ignore_spectator(self, ignore: bool) -> None:
        """Toggle spectator movement during replay.

        Args:
            ignore: If ``True``, the spectator camera stays at its
                current position instead of following the recording.
        """
        self.client.set_replayer_ignore_spectator(ignore)

    def find_hero_id(self) -> Optional[int]:
        """Detect the hero (ego) vehicle ID from recording metadata.

        Returns:
            The actor ID of the hero vehicle, or ``None`` if not found.
        """
        info = self.client.show_recorder_file_info(self.filename, True)
        for segment in info.split("Create "):
            if "hero" in segment:
                try:
                    actor_id = int(segment.split(": ")[0])
                    logger.info("Detected hero vehicle with ID %d", actor_id)
                    return actor_id
                except (ValueError, IndexError):
                    continue
        logger.warning("No hero vehicle found in recording.")
        return None

    def get_duration(self) -> float:
        """Extract the total duration of the recording in seconds.

        Returns:
            Duration in seconds.
        """
        info = self.client.show_recorder_file_info(self.filename, False)
        try:
            duration = float(info.split("Duration: ")[-1].split(" ")[0])
            return duration
        except (ValueError, IndexError):
            logger.warning("Could not parse recording duration.")
            return 0.0

    def run_synchronized(
        self,
        start_time: float = 0.0,
        duration: float = 0.0,
        follow_id: int = 0,
        time_factor: float = 1.0,
        fps: int = 20,
    ) -> None:
        """Replay in synchronous mode with controlled ticking.

        Sets the world to synchronous mode, starts the replay, and ticks
        through the recording. Restores original settings afterwards.

        Args:
            start_time: Seconds offset from the start.
            duration: Playback duration (0 = full recording).
            follow_id: Actor ID for spectator camera.
            time_factor: Playback speed multiplier.
            fps: Target frames per second for ticking.
        """
        world = self.client.get_world()
        original_settings = world.get_settings()

        try:
            # Enable synchronous mode
            settings = world.get_settings()
            settings.synchronous_mode = True
            settings.fixed_delta_seconds = 1.0 / fps
            world.apply_settings(settings)

            # Start replay
            self.start(start_time, duration, follow_id)
            self.set_time_factor(time_factor)

            # Calculate playback duration
            playback_duration = duration if duration > 0 else self.get_duration()
            if start_time > 0:
                playback_duration -= start_time

            num_ticks = int(playback_duration * fps / time_factor)
            logger.info(
                "Synchronized replay: %d ticks at %d FPS (%.1fx speed)",
                num_ticks,
                fps,
                time_factor,
            )

            for i in range(num_ticks):
                world.tick()
                if (i + 1) % (num_ticks // 10 or 1) == 0:
                    logger.info(
                        "  Replay progress: %.0f%%",
                        100 * (i + 1) / num_ticks,
                    )

            logger.info("Synchronized replay complete.")

        finally:
            self.stop()
            world.apply_settings(original_settings)

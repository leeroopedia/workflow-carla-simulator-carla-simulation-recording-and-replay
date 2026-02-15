"""
Recording inspector — extract metadata from CARLA recording files.

Provides structured access to recording file information such as
duration, map name, frame count, and actor lifecycle events.
"""

import logging
import re
from dataclasses import dataclass, field
from typing import List, Optional

import carla

logger = logging.getLogger(__name__)


@dataclass
class RecordingMetadata:
    """Parsed metadata from a CARLA recording file."""

    raw_info: str
    """Full text output from ``show_recorder_file_info``."""
    duration: float = 0.0
    """Total duration of the recording in seconds."""
    map_name: str = ""
    """Name of the map used in the recording."""
    frame_count: int = 0
    """Total number of frames recorded."""
    actors_created: List[str] = field(default_factory=list)
    """List of actor creation descriptions."""
    actors_destroyed: List[str] = field(default_factory=list)
    """List of actor destruction descriptions."""


class RecordingInspector:
    """Inspect a CARLA recording file without replaying it.

    Args:
        client: Connected CARLA client.
        filename: Path to the ``.rec`` recording file.
    """

    def __init__(self, client: carla.Client, filename: str) -> None:
        self.client = client
        self.filename = filename

    def get_info(self, show_all: bool = False) -> str:
        """Retrieve raw recording info text.

        Args:
            show_all: If ``True``, include every frame's detail.
                If ``False``, only frames with events are shown.

        Returns:
            Formatted text report from the CARLA server.
        """
        return self.client.show_recorder_file_info(self.filename, show_all)

    def get_metadata(self) -> RecordingMetadata:
        """Parse recording file into structured metadata.

        Returns:
            A :class:`RecordingMetadata` instance with parsed fields.
        """
        raw = self.get_info(show_all=False)
        metadata = RecordingMetadata(raw_info=raw)

        # Parse duration
        match = re.search(r"Duration:\s*([\d.]+)", raw)
        if match:
            metadata.duration = float(match.group(1))

        # Parse map name
        match = re.search(r"Map:\s*(\S+)", raw)
        if match:
            metadata.map_name = match.group(1)

        # Parse frame count
        match = re.search(r"Frames:\s*(\d+)", raw)
        if match:
            metadata.frame_count = int(match.group(1))

        # Parse actor events
        for line in raw.splitlines():
            stripped = line.strip()
            if stripped.startswith("Create"):
                metadata.actors_created.append(stripped)
            elif stripped.startswith("Destroy"):
                metadata.actors_destroyed.append(stripped)

        logger.info(
            "Recording: map=%s, duration=%.1f s, frames=%d, "
            "created=%d actors, destroyed=%d actors",
            metadata.map_name,
            metadata.duration,
            metadata.frame_count,
            len(metadata.actors_created),
            len(metadata.actors_destroyed),
        )
        return metadata

    def save_info(self, output_path: str, show_all: bool = True) -> None:
        """Save recording info to a text file.

        Args:
            output_path: Destination file path.
            show_all: Whether to include all frames' details.
        """
        info = self.get_info(show_all=show_all)
        with open(output_path, "w") as f:
            f.write(info)
        logger.info("Recording info saved to %s", output_path)

    def list_actor_ids(self) -> List[int]:
        """Extract all actor IDs created during the recording.

        Returns:
            Sorted list of unique actor IDs.
        """
        raw = self.get_info(show_all=False)
        ids: set = set()
        for segment in raw.split("Create "):
            try:
                actor_id = int(segment.split(":")[0].strip())
                ids.add(actor_id)
            except (ValueError, IndexError):
                continue
        return sorted(ids)

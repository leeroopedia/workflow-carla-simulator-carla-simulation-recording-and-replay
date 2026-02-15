"""
Unit tests for RecordingInspector metadata parsing.

Tests verify the regex-based parsing without a live CARLA server.
"""

import unittest
from unittest.mock import MagicMock

from src.analysis.inspector import RecordingInspector, RecordingMetadata


SAMPLE_INFO = """\
Version: 2
Map: Town05
Date: 02/15/2026 12:00:00

Frame 1 at 0.0 seconds
 Create 1: vehicle.tesla.model3 (1) at (100.0, 200.0, 0.5)
 Create 2: walker.pedestrian.0001 (2) at (150.0, 250.0, 0.5)

Frame 100 at 5.0 seconds
 Destroy 2

Frames: 200
Duration: 10.0 seconds
"""


class TestRecordingMetadataParsing(unittest.TestCase):
    """Test that get_metadata correctly parses sample info text."""

    def setUp(self) -> None:
        mock_client = MagicMock()
        mock_client.show_recorder_file_info.return_value = SAMPLE_INFO
        self.inspector = RecordingInspector(
            client=mock_client, filename="test.rec"
        )

    def test_duration(self) -> None:
        meta = self.inspector.get_metadata()
        self.assertAlmostEqual(meta.duration, 10.0)

    def test_map_name(self) -> None:
        meta = self.inspector.get_metadata()
        self.assertEqual(meta.map_name, "Town05")

    def test_frame_count(self) -> None:
        meta = self.inspector.get_metadata()
        self.assertEqual(meta.frame_count, 200)

    def test_actors_created(self) -> None:
        meta = self.inspector.get_metadata()
        self.assertEqual(len(meta.actors_created), 2)

    def test_actors_destroyed(self) -> None:
        meta = self.inspector.get_metadata()
        self.assertEqual(len(meta.actors_destroyed), 1)


if __name__ == "__main__":
    unittest.main()

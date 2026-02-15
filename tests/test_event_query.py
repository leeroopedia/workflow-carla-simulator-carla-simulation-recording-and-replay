"""
Unit tests for the event query engine's parsing logic.

These tests verify the text parsing without requiring a running CARLA server.
"""

import unittest
from unittest.mock import MagicMock, patch

from src.analysis.event_query import (
    ACTOR_TYPE_ALIASES,
    BlockedActorEvent,
    CollisionEvent,
    EventQueryEngine,
)


class TestActorTypeAliases(unittest.TestCase):
    """Verify human-readable names map to the correct single-char codes."""

    def test_vehicle(self) -> None:
        self.assertEqual(ACTOR_TYPE_ALIASES["vehicle"], "v")

    def test_walker(self) -> None:
        self.assertEqual(ACTOR_TYPE_ALIASES["walker"], "w")

    def test_pedestrian_alias(self) -> None:
        self.assertEqual(ACTOR_TYPE_ALIASES["pedestrian"], "w")

    def test_any(self) -> None:
        self.assertEqual(ACTOR_TYPE_ALIASES["any"], "a")

    def test_hero(self) -> None:
        self.assertEqual(ACTOR_TYPE_ALIASES["hero"], "h")


class TestCollisionEventDataclass(unittest.TestCase):
    """Verify CollisionEvent dataclass works correctly."""

    def test_creation(self) -> None:
        event = CollisionEvent(
            time=10.5,
            type1="vehicle.tesla.model3",
            id1=42,
            type2="walker.pedestrian.0001",
            id2=99,
        )
        self.assertEqual(event.time, 10.5)
        self.assertEqual(event.id1, 42)
        self.assertEqual(event.id2, 99)


class TestBlockedActorEventDataclass(unittest.TestCase):
    """Verify BlockedActorEvent dataclass works correctly."""

    def test_creation(self) -> None:
        event = BlockedActorEvent(
            time=45.0,
            actor_id=12,
            description="vehicle.audi.a2",
            duration=35.5,
        )
        self.assertEqual(event.time, 45.0)
        self.assertEqual(event.actor_id, 12)
        self.assertAlmostEqual(event.duration, 35.5)


if __name__ == "__main__":
    unittest.main()

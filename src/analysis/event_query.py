"""
Event query engine — extract collisions and blocked-actor events
from CARLA recording files.

Provides both raw text output and structured parsing of collision
and blocked-vehicle events for automated analysis.
"""

import logging
import re
from dataclasses import dataclass
from typing import List

import carla

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# Data classes for structured results
# ------------------------------------------------------------------

@dataclass
class CollisionEvent:
    """A single collision extracted from a recording."""

    time: float
    """Simulation time of the collision in seconds."""
    type1: str
    """Description of the first actor involved."""
    id1: int
    """Actor ID of the first actor."""
    type2: str
    """Description of the second actor involved."""
    id2: int
    """Actor ID of the second actor."""


@dataclass
class BlockedActorEvent:
    """An actor that was stationary beyond the configured thresholds."""

    time: float
    """Simulation time when the actor was detected as blocked."""
    actor_id: int
    """ID of the blocked actor."""
    description: str
    """Actor type description."""
    duration: float
    """How long the actor was blocked, in seconds."""


# ------------------------------------------------------------------
# Actor type filter aliases
# ------------------------------------------------------------------

ACTOR_TYPE_ALIASES = {
    "hero": "h",
    "vehicle": "v",
    "walker": "w",
    "pedestrian": "w",
    "traffic_light": "t",
    "other": "o",
    "any": "a",
    "all": "a",
}


class EventQueryEngine:
    """Query collision and blocked-actor events from a recording.

    Args:
        client: Connected CARLA client.
        filename: Path to the ``.rec`` recording file.
    """

    def __init__(self, client: carla.Client, filename: str) -> None:
        self.client = client
        self.filename = filename

    # ------------------------------------------------------------------
    # Collision queries
    # ------------------------------------------------------------------

    def query_collisions_raw(
        self,
        type1: str = "a",
        type2: str = "a",
    ) -> str:
        """Get raw collision report text from the recording.

        Args:
            type1: Filter for the first actor type. Accepts single-char
                codes (``'v'``, ``'w'``, ``'h'``, ``'t'``, ``'o'``,
                ``'a'``) or human-readable names (``'vehicle'``,
                ``'walker'``, ``'any'``, etc.).
            type2: Filter for the second actor type (same codes).

        Returns:
            Formatted collision report string.
        """
        t1 = ACTOR_TYPE_ALIASES.get(type1.lower(), type1)
        t2 = ACTOR_TYPE_ALIASES.get(type2.lower(), type2)
        return self.client.show_recorder_collisions(self.filename, t1, t2)

    def query_collisions(
        self,
        type1: str = "a",
        type2: str = "a",
    ) -> List[CollisionEvent]:
        """Parse collisions into structured :class:`CollisionEvent` objects.

        Args:
            type1: Actor type filter for the first participant.
            type2: Actor type filter for the second participant.

        Returns:
            List of :class:`CollisionEvent` instances.
        """
        raw = self.query_collisions_raw(type1, type2)
        events: List[CollisionEvent] = []

        # The CARLA output format for each collision line is:
        #   Time  Types  Id  Description  with  Id  Description
        for line in raw.splitlines():
            line = line.strip()
            if not line or line.startswith("Version") or line.startswith("Collisions"):
                continue
            # Attempt to parse structured collision lines
            parts = re.match(
                r"^\s*([\d.]+)\s+.*?(\d+)\s+(.*?)\s+with\s+(\d+)\s+(.*)",
                line,
            )
            if parts:
                events.append(
                    CollisionEvent(
                        time=float(parts.group(1)),
                        id1=int(parts.group(2)),
                        type1=parts.group(3).strip(),
                        id2=int(parts.group(4)),
                        type2=parts.group(5).strip(),
                    )
                )

        logger.info("Found %d collision events.", len(events))
        return events

    # ------------------------------------------------------------------
    # Blocked-actor queries
    # ------------------------------------------------------------------

    def query_blocked_raw(
        self,
        min_time: float = 30.0,
        min_distance: float = 10.0,
    ) -> str:
        """Get raw blocked-actors report from the recording.

        Args:
            min_time: Minimum seconds an actor must be stationary to
                be considered blocked.
            min_distance: Minimum distance in centimeters below which
                an actor is considered stationary.

        Returns:
            Formatted blocked-actors report string.
        """
        return self.client.show_recorder_actors_blocked(
            self.filename, min_time, min_distance
        )

    def query_blocked(
        self,
        min_time: float = 30.0,
        min_distance: float = 10.0,
    ) -> List[BlockedActorEvent]:
        """Parse blocked actors into structured objects.

        Args:
            min_time: Minimum seconds stationary.
            min_distance: Minimum distance (cm) threshold.

        Returns:
            List of :class:`BlockedActorEvent` instances.
        """
        raw = self.query_blocked_raw(min_time, min_distance)
        events: List[BlockedActorEvent] = []

        for line in raw.splitlines():
            line = line.strip()
            if not line or line.startswith("Version") or line.startswith("Blocked"):
                continue
            parts = re.match(
                r"^\s*([\d.]+)\s+.*?(\d+)\s+(.*?)\s+duration\s+([\d.]+)",
                line,
            )
            if parts:
                events.append(
                    BlockedActorEvent(
                        time=float(parts.group(1)),
                        actor_id=int(parts.group(2)),
                        description=parts.group(3).strip(),
                        duration=float(parts.group(4)),
                    )
                )

        logger.info("Found %d blocked-actor events.", len(events))
        return events

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------

    def summary(self) -> str:
        """Generate a one-line summary of key events in the recording.

        Returns:
            Human-readable summary string.
        """
        collisions = self.query_collisions("a", "a")
        blocked = self.query_blocked()
        vv = sum(1 for c in collisions if "vehicle" in c.type1.lower() and "vehicle" in c.type2.lower())
        vw = sum(1 for c in collisions if "vehicle" in c.type1.lower() and "walker" in c.type2.lower())
        return (
            f"Collisions: {len(collisions)} total "
            f"({vv} vehicle-vehicle, {vw} vehicle-pedestrian) | "
            f"Blocked actors: {len(blocked)}"
        )

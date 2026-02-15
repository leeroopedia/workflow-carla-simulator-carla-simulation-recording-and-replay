"""Shared utilities for CARLA connection and traffic generation."""

from src.utils.connection import connect_carla
from src.utils.traffic import TrafficScenario

__all__ = ["connect_carla", "TrafficScenario"]

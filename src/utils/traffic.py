"""
Traffic scenario helper for generating NPC traffic during recording.

Spawns vehicles and pedestrians so the recording captures realistic
traffic interactions.
"""

import logging
import random
import time
from typing import List, Optional

import carla

logger = logging.getLogger(__name__)


class TrafficScenario:
    """Spawn and manage NPC traffic for a recording session.

    Args:
        client: Connected CARLA client.
        num_vehicles: Number of NPC vehicles to spawn.
        num_walkers: Number of pedestrian walkers to spawn.
        tm_port: Traffic Manager port.
        seed: Random seed for reproducibility (``None`` for random).
    """

    def __init__(
        self,
        client: carla.Client,
        num_vehicles: int = 30,
        num_walkers: int = 10,
        tm_port: int = 8000,
        seed: Optional[int] = None,
    ) -> None:
        self.client = client
        self.num_vehicles = num_vehicles
        self.num_walkers = num_walkers
        self.tm_port = tm_port
        self.seed = seed if seed is not None else int(time.time())

        self._vehicle_ids: List[int] = []
        self._walker_ids: List[int] = []
        self._controller_ids: List[int] = []

        random.seed(self.seed)

    def spawn(self) -> None:
        """Spawn vehicles and walkers into the world."""
        world = self.client.get_world()
        traffic_manager = self.client.get_trafficmanager(self.tm_port)
        traffic_manager.set_global_distance_to_leading_vehicle(2.5)

        self._spawn_vehicles(world, traffic_manager)
        self._spawn_walkers(world)

    def cleanup(self) -> None:
        """Destroy all spawned actors."""
        logger.info("Cleaning up traffic actors ...")
        # Stop walker controllers first
        world = self.client.get_world()
        controllers = world.get_actors(self._controller_ids)
        for ctrl in controllers:
            ctrl.stop()

        # Batch destroy everything
        all_ids = self._vehicle_ids + self._walker_ids + self._controller_ids
        if all_ids:
            self.client.apply_batch(
                [carla.command.DestroyActor(x) for x in all_ids]
            )
        logger.info(
            "Destroyed %d vehicles, %d walkers, %d controllers.",
            len(self._vehicle_ids),
            len(self._walker_ids),
            len(self._controller_ids),
        )
        self._vehicle_ids.clear()
        self._walker_ids.clear()
        self._controller_ids.clear()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _spawn_vehicles(
        self,
        world: carla.World,
        traffic_manager: carla.TrafficManager,
    ) -> None:
        """Batch-spawn NPC vehicles with autopilot enabled."""
        blueprints = world.get_blueprint_library().filter("vehicle.*")
        # Remove bicycles / motorcycles for simpler traffic
        blueprints = [
            bp
            for bp in blueprints
            if int(bp.get_attribute("number_of_wheels")) >= 4
        ]

        spawn_points = world.get_map().get_spawn_points()
        random.shuffle(spawn_points)
        count = min(self.num_vehicles, len(spawn_points))

        batch: list = []
        for i in range(count):
            bp = random.choice(blueprints)
            if bp.has_attribute("color"):
                color = random.choice(
                    bp.get_attribute("color").recommended_values
                )
                bp.set_attribute("color", color)
            bp.set_attribute("role_name", "autopilot")
            batch.append(
                carla.command.SpawnActor(bp, spawn_points[i]).then(
                    carla.command.SetAutopilot(
                        carla.command.FutureActor,
                        True,
                        traffic_manager.get_port(),
                    )
                )
            )

        results = self.client.apply_batch_sync(batch, True)
        for res in results:
            if not res.error:
                self._vehicle_ids.append(res.actor_id)

        logger.info(
            "Spawned %d / %d vehicles.", len(self._vehicle_ids), count
        )

    def _spawn_walkers(self, world: carla.World) -> None:
        """Spawn pedestrian walkers with AI controllers."""
        walker_bps = world.get_blueprint_library().filter(
            "walker.pedestrian.*"
        )
        controller_bp = world.get_blueprint_library().find(
            "controller.ai.walker"
        )

        spawn_points: list = []
        for _ in range(self.num_walkers):
            loc = world.get_random_location_from_navigation()
            if loc is not None:
                spawn_points.append(
                    carla.Transform(loc, carla.Rotation())
                )

        # Batch spawn walkers
        batch = [
            carla.command.SpawnActor(random.choice(walker_bps), sp)
            for sp in spawn_points
        ]
        results = self.client.apply_batch_sync(batch, True)
        walker_ids = [r.actor_id for r in results if not r.error]

        # Batch spawn controllers
        batch = [
            carla.command.SpawnActor(
                controller_bp,
                carla.Transform(),
                w_id,
            )
            for w_id in walker_ids
        ]
        results = self.client.apply_batch_sync(batch, True)
        controller_ids = [r.actor_id for r in results if not r.error]

        self._walker_ids = walker_ids
        self._controller_ids = controller_ids

        # Start controllers walking to random locations
        controllers = world.get_actors(controller_ids)
        for ctrl in controllers:
            ctrl.start()
            ctrl.go_to_location(world.get_random_location_from_navigation())
            ctrl.set_max_speed(1.4 + random.random() * 0.6)

        logger.info("Spawned %d walkers with controllers.", len(walker_ids))

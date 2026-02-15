"""
Utilities for connecting to a running CARLA simulator server.

Provides a helper function that creates a carla.Client with
configurable host, port, and timeout settings.
"""

import logging
from typing import Optional

import carla

logger = logging.getLogger(__name__)


def connect_carla(
    host: str = "localhost",
    port: int = 2000,
    timeout: float = 30.0,
    worker_threads: int = 0,
) -> carla.Client:
    """Connect to a running CARLA server and return the client.

    Args:
        host: IP address of the CARLA server.
        port: TCP port of the CARLA server.
        timeout: Connection timeout in seconds.
        worker_threads: Number of async worker threads (0 = auto).

    Returns:
        A connected ``carla.Client`` instance.

    Raises:
        RuntimeError: If the connection cannot be established.
    """
    logger.info("Connecting to CARLA server at %s:%d ...", host, port)
    try:
        client = carla.Client(host, port, worker_threads)
        client.set_timeout(timeout)
        server_version = client.get_server_version()
        client_version = client.get_client_version()
        logger.info(
            "Connected — server v%s, client v%s",
            server_version,
            client_version,
        )
        return client
    except Exception as exc:
        raise RuntimeError(
            f"Failed to connect to CARLA at {host}:{port}: {exc}"
        ) from exc

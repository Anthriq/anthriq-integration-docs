"""
Instinct Headset Service Discovery for Python

This package provides functionality to discover Nexstem Instinct headsets
on the local network using UDP broadcast, similar to the Node.js SDK.
"""

from .discovery import discover, DiscoveredHeadset
from .streams import (
    create_stream,
    start_stream,
    stop_stream,
    kill_stream,
    StreamError,
    StreamCreationError,
    StreamOperationError,
)
from .types import (
    DiscoveryChannel,
    HeadsetCapabilities,
    DiscoveryResponse,
)

__version__ = "1.5.1"
__all__ = [
    # Discovery
    "discover",
    "DiscoveredHeadset",
    "DiscoveryChannel",
    "HeadsetCapabilities",
    "DiscoveryResponse",
    # Streams
    "create_stream",
    "start_stream",
    "stop_stream",
    "kill_stream",
    "StreamError",
    "StreamCreationError",
    "StreamOperationError",
]

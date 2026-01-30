"""
Service discovery implementation for Instinct headsets.

This module provides the core discovery functionality using UDP broadcast
to find Instinct headsets on the local network.
"""

import json
import socket
import threading
import time
from typing import List, Optional

from .types import DiscoveredHeadset, DiscoveryResponse


def discover(
    timeout: float = 3.0,
    discovery_port: int = 48010,
    debug: bool = False,
) -> List[DiscoveredHeadset]:
    """
    Discovers all Instinct headsets on the local network.

    Uses UDP broadcast to find headsets and returns instances for each one found.

    Args:
        timeout: Timeout in seconds for the discovery process (default: 3.0)
        discovery_port: Port to use for broadcasting discovery messages (default: 48010)
        debug: Whether to enable debug mode (default: False)

    Returns:
        List of DiscoveredHeadset objects with metadata

    Raises:
        OSError: If there's a network error during the discovery process

    Example:
        >>> # Discover headsets with default timeout
        >>> discovered = discover()
        >>> for device in discovered:
        ...     print(f"Found {device.discovery_data.name} at {device.ip_address}")
        ...     print(f"Model: {device.discovery_data.model}, Version: {device.discovery_data.version}")

        >>> # Discover headsets with a longer timeout
        >>> discovered = discover(timeout=5.0)
    """
    discovered_devices: List[DiscoveredHeadset] = []
    devices_lock = threading.Lock()
    stop_event = threading.Event()

    # Create a UDP socket for receiving responses
    receive_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receive_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    receive_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

    try:
        # Bind to any available port (0 = OS chooses)
        receive_socket.bind(("", 0))
        response_port = receive_socket.getsockname()[1]

        # Set socket timeout for receiving
        receive_socket.settimeout(0.1)  # Small timeout for checking stop_event

        # Create a UDP socket for broadcasting
        broadcast_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        broadcast_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

        def receive_responses():
            """Thread function to receive discovery responses."""
            while not stop_event.is_set():
                try:
                    data, addr = receive_socket.recvfrom(4096)
                    ip_address = addr[0]

                    try:
                        message_str = data.decode("utf-8")
                        discovery_dict = json.loads(message_str)

                        # Validate that we have the required fields
                        if all(
                            key in discovery_dict
                            for key in ["name", "model", "version"]
                        ):
                            discovery_data = DiscoveryResponse.from_dict(
                                discovery_dict
                            )

                            with devices_lock:
                                # Check if we already have this device
                                if not any(
                                    d.ip_address == ip_address
                                    for d in discovered_devices
                                ):
                                    discovered_devices.append(
                                        DiscoveredHeadset(
                                            ip_address=ip_address,
                                            discovery_data=discovery_data,
                                        )
                                    )
                                    if debug:
                                        print(
                                            f"Discovered: {discovery_data.name} "
                                            f"at {ip_address}"
                                        )
                        else:
                            if debug:
                                print(
                                    f"Received incomplete discovery response "
                                    f"from {ip_address}"
                                )
                    except (json.JSONDecodeError, KeyError, ValueError) as error:
                        if debug:
                            print(
                                f"Failed to parse discovery response from "
                                f"{ip_address}: {error}"
                            )

                except socket.timeout:
                    # Continue checking stop_event
                    continue
                except OSError:
                    # Socket closed or error, exit thread
                    break

        # Start the receive thread
        receive_thread = threading.Thread(target=receive_responses, daemon=True)
        receive_thread.start()

        # Format the discovery message to include our response port
        message = f"INSTINCT_DISCOVER:{response_port}".encode("utf-8")

        # Send the broadcast
        try:
            broadcast_socket.sendto(
                message, ("255.255.255.255", discovery_port)
            )
            if debug:
                print(f"Sent discovery broadcast on port {discovery_port}")

            # Wait for responses for the specified timeout period
            time.sleep(timeout)

        except OSError as error:
            raise OSError(f"Failed to send discovery broadcast: {error}")

        finally:
            # Signal the receive thread to stop
            stop_event.set()

            # Close sockets
            broadcast_socket.close()
            receive_socket.close()

            # Wait for receive thread to finish (with timeout)
            receive_thread.join(timeout=0.5)

    except OSError as error:
        receive_socket.close()
        raise OSError(f"Network error during discovery: {error}")

    return discovered_devices

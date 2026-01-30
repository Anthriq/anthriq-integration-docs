#!/usr/bin/env python3
"""
Basic Discovery Example

This example demonstrates the simplest way to discover Instinct headsets
on the local network using the default settings.
"""

import sys
from pathlib import Path

# Add parent directory to path to import instinct_discovery
sys.path.insert(0, str(Path(__file__).parent.parent))

from instinct_discovery import discover


def main():
    """Discover and display all Instinct headsets."""
    print("Discovering Instinct headsets on the local network...")
    print("This may take a few seconds...\n")

    try:
        # Discover headsets with default timeout (3 seconds)
        discovered = discover()

        if not discovered:
            print("No headsets found on the network.")
            print("Make sure:")
            print("  - The headset is powered on")
            print("  - The headset is on the same network")
            print("  - Firewall allows UDP broadcasts on port 48010")
            return

        print(f"Found {len(discovered)} headset(s):\n")

        for i, device in enumerate(discovered, 1):
            print(f"Headset {i}:")
            print(f"  Name: {device.discovery_data.name}")
            print(f"  IP Address: {device.ip_address}")
            print(f"  Model: {device.discovery_data.model}")
            print(f"  Version: {device.discovery_data.version}")
            print(f"  Capabilities:")
            print(f"    - Motors: {device.discovery_data.capabilities.motors}")
            print(f"    - IMU: {device.discovery_data.capabilities.imu}")
            print(f"    - Impedance: {device.discovery_data.capabilities.impedance}")
            print(f"  Channels: {len(device.discovery_data.channels)}")
            print()

    except OSError as error:
        print(f"Network error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()

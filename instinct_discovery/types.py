"""
Type definitions for headset discovery operations.

This module contains the data classes used for discovering Instinct headsets
on the local network and representing discovery responses.
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class DiscoveryChannel:
    """Channel information from discovery response."""

    name: str
    """Channel name (e.g., "C3", "O1")"""
    is_connected: bool
    """Whether the channel is currently connected"""
    data_type: str
    """Type of data this channel provides (e.g., "eeg", "cms", "drl")"""
    is_motor_connected: bool
    """Whether the motor for this channel is connected"""
    channel_index: int
    """Index of the channel"""

    @classmethod
    def from_dict(cls, data: dict) -> "DiscoveryChannel":
        """Create a DiscoveryChannel from a dictionary."""
        return cls(
            name=data["name"],
            is_connected=data["isConnected"],
            data_type=data["dataType"],
            is_motor_connected=data["isMotorConnected"],
            channel_index=data["channelIndex"],
        )


@dataclass
class HeadsetCapabilities:
    """Capabilities of the discovered headset."""

    motors: bool
    """Whether the headset has motor control capabilities"""
    imu: bool
    """Whether the headset has IMU (Inertial Measurement Unit) capabilities"""
    impedance: bool
    """Whether the headset has impedance measurement capabilities"""

    @classmethod
    def from_dict(cls, data: dict) -> "HeadsetCapabilities":
        """Create a HeadsetCapabilities from a dictionary."""
        return cls(
            motors=data["motors"],
            imu=data["imu"],
            impedance=data["impedance"],
        )


@dataclass
class DiscoveryResponse:
    """Discovery response from a headset during network discovery."""

    name: str
    """Name of the headset"""
    model: str
    """Model of the headset"""
    version: str
    """Firmware version of the headset"""
    capabilities: HeadsetCapabilities
    """Capabilities of the headset"""
    channels: List[DiscoveryChannel]
    """Array of available channels"""

    @classmethod
    def from_dict(cls, data: dict) -> "DiscoveryResponse":
        """Create a DiscoveryResponse from a dictionary."""
        return cls(
            name=data["name"],
            model=data["model"],
            version=data["version"],
            capabilities=HeadsetCapabilities.from_dict(data["capabilities"]),
            channels=[
                DiscoveryChannel.from_dict(channel)
                for channel in data["channels"]
            ],
        )


@dataclass
class DiscoveredHeadset:
    """Result of headset discovery including discovery metadata."""

    ip_address: str
    """IP address of the discovered headset"""
    discovery_data: DiscoveryResponse
    """Discovery response data from the headset"""

    def __repr__(self) -> str:
        """String representation of the discovered headset."""
        return (
            f"DiscoveredHeadset(ip_address='{self.ip_address}', "
            f"name='{self.discovery_data.name}', "
            f"model='{self.discovery_data.model}', "
            f"version='{self.discovery_data.version}')"
        )

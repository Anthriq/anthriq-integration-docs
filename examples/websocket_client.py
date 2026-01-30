#!/usr/bin/env python3
"""
WebSocket Client Example for Instinct Headsets

This example demonstrates how to:
1. Connect to an existing stream's WebSocket output
2. Receive Protobuf-encoded data
3. Decode the data using the generated Protocol Buffer classes
"""

import asyncio
import json
import sys
from pathlib import Path
import time
from typing import Optional

import websockets

# Add parent directory to path to allow importing from proto and instinct_discovery
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import the generated protobuf classes
# Ensure proto/packets_pb2.py exists (compile packets.proto if needed)
try:
    from proto.packets_pb2 import TimeSeriesPacket
except ImportError:
    print("Error: Could not import protobuf classes.")
    print("Make sure 'proto/packets_pb2.py' exists.")
    print("You may need to generate it from 'proto/packets.proto' using protoc.")
    sys.exit(1)


def load_config(config_path: str = "config.json") -> dict:
    """Load configuration from JSON file."""
    config_file = Path(__file__).parent.parent / config_path
    if not config_file.exists():
        # Default config if file not found
        return {"headset": {"ip_address": "192.168.1.100", "port": 42069}}
    
    with open(config_file, "r") as f:
        return json.load(f)


import pprint


async def consume_data(ip: str, port: int) -> None:
    """
    Connect to the device WebSocket and consume real-time data.
    Receives binary messages, decodes as TimeSeriesPacket, and processes data.
    Data layout: [Channel][Sample]. Access raw values as
    packet.channels[channel_index].values[sample_index].
    """
    uri = f"ws://{ip}:{port}"
    async with websockets.connect(uri) as websocket:
        while True:
            # 1. Receive binary message
            message = await websocket.recv()

            # 2. Decode Protobuf
            packet = TimeSeriesPacket()
            packet.ParseFromString(message)

            # 3. Process Data
            # Data comes as [Channel][Sample]. Reshape if needed.
            if packet.channels:
                num_samples = len(packet.channels[0].values)
                num_channels = len(packet.channels)

                print(f"Received packet: {num_channels} channels x {num_samples} samples")

                # Access raw values: packet.channels[channel_index].values[sample_index]
                # Example: first channel, first sample
                # value = packet.channels[0].values[0]
                # Example: reshape to time-major (list of samples, each sample = list of channel values)
                # time_major = [[ch.values[i] for ch in packet.channels] for i in range(num_samples)]


async def connect_and_stream(ip_address: str, websocket_port: int, duration: Optional[float] = None):
    """
    Connect to the headset's WebSocket server and stream data.
    
    Args:
        ip_address: IP address of the headset
        websocket_port: Port of the WebSocket output node (e.g., 36006)
        duration: Optional duration in seconds to stream for. If None, stream indefinitely.
    """
    uri = f"ws://{ip_address}:{websocket_port}"
    print(f"Connecting to WebSocket at {uri}...")
    
    try:
        async with websockets.connect(uri) as websocket:
            print(f"✓ Connected to {uri}")
            print("Listening for data packets...")
            print("-" * 50)
            
            packet_count = 0
            start_time = time.time()
            
            while True:
                # Check duration
                if duration is not None and (time.time() - start_time) > duration:
                    print(f"\nTime limit of {duration}s reached.")
                    break

                try:
                    # Receive binary message with timeout
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                    except asyncio.TimeoutError:
                        continue
                    
                    packet_count += 1
                    msg_len = len(message)
                    
                    # Assume TimeSeriesPacket
                    packet = TimeSeriesPacket()
                    try:
                        # Parse the protobuf message
                        packet.ParseFromString(message)
                        
                        # Reshape data: Channel-Major -> Time-Major
                        formatted_samples = []
                        num_samples = 0
                        
                        if packet.channels:
                            num_samples = len(packet.channels[0].values)
                            for i in range(num_samples):
                                time_point = [ch.values[i] for ch in packet.channels]
                                formatted_samples.append(time_point)
                        
                        # Always print the first few packets to ensure visibility
                        # Then throttle to avoid flooding
                        if packet_count <= 5 or packet_count % 10 == 0:
                            current_time = time.time()
                            elapsed = current_time - start_time
                            fps = packet_count / elapsed if elapsed > 0 else 0
                            
                            print(f"\nPacket #{packet_count} | {msg_len} bytes | {fps:.1f} PPS")
                            print(f"  Dimensions: {len(packet.channels)} channels x {num_samples} samples")
                            
                            if formatted_samples:
                                print("  Data (First sample):")
                                pprint.pprint(formatted_samples[0])
                        
                    except Exception as e:
                        print(f"Failed to parse Protobuf message: {e}")

                except websockets.exceptions.ConnectionClosed:
                    print("WebSocket connection closed")
                    break
                except Exception as e:
                    print(f"Error receiving/processing message: {e}")
                    break
                    
    except ConnectionRefusedError:
        print(f"✗ Connection refused to {uri}")
        print("  Ensure the stream is RUNNING and the WebSocket output node is configured on this port.")
    except Exception as e:
        print(f"✗ Failed to connect: {e}")


def main():
    """Main entry point."""
    print("Instinct WebSocket Client")
    print("=" * 50)
    
    # Load configuration
    config = load_config()
    ip_address = config.get("headset", {}).get("ip_address")
    
    if not ip_address:
        print("Error: headset IP address not found in config.json")
        sys.exit(1)
        
    # Standard WebSocket port used in the stream_management.py example
    # This matches the "port": 36006 in the WebSocket node config
    WEBSOCKET_PORT = 36006
    
    print("\nInstructions:")
    print("1. Ensure 'stream_management.py' (or similar) is running to create/start the stream.")
    print("2. The stream must have a WebSocket output node listening on port 36006.")
    print("3. Press Ctrl+C to exit this client.\n")
    
    try:
        # Run the async client
        asyncio.run(connect_and_stream(ip_address, WEBSOCKET_PORT))
    except KeyboardInterrupt:
        print("\nClient stopped by user.")


if __name__ == "__main__":
    main()

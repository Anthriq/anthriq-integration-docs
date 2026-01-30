# Anthriq Device Integration — Python SDK

<p align="center">
  <img src="docs/assets/anthriq-logomark.png" alt="Anthriq" width="120" height="120">
</p>

Python SDK for integrating with **Anthriq** devices. Discover devices on your network, create and control data streams, and consume real-time data via WebSockets. This SDK is built for the **Instinct** headset and is designed to work with other Anthriq products.

---

## Features

- **Device discovery** — Find Anthriq devices on the local network via UDP broadcast (no manual IP entry required).
- **Stream management** — Create, start, stop, and delete data pipelines (nodes and pipes) on the device over HTTP.
- **Real-time data** — Consume stream data over WebSocket; decode binary Protocol Buffer payloads with included types.
- **Minimal dependencies** — Discovery and stream APIs use only the Python standard library; `protobuf` and `websockets` are required only for data consumption.

---

## Requirements

- **Python** 3.8 or newer  
- **Network** — Device and host on the same LAN (UDP port `48010` for discovery; device HTTP API on port `42069` by default)

---

## Installation

1. **Clone or download** this repository and change into the project directory (the one containing `requirements.txt`).

2. **Create and activate a virtual environment:**

   ```bash
   python3 -m venv venv
   source venv/bin/activate          # macOS / Linux
   # or:  venv\Scripts\activate     # Windows
   ```

3. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

   This installs `protobuf` and `websockets`. See [requirements.txt](requirements.txt) for versions and notes.

---

## Quick Start

```python
from instinct_discovery import discover, create_stream, start_stream

# 1. Discover devices on the local network
devices = discover(timeout=3.0)
if not devices:
    print("No devices found. Ensure the device is on and on the same network.")
    exit(1)

target = devices[0]
print(f"Found: {target.discovery_data.name} at {target.ip_address}")

# 2. Define a stream: EEG source → WebSocket output
nodes = [
    {
        "type": "EXECUTABLE",
        "executable": "node /usr/share/engines/worker-scripts/EEGStream.js",
        "config": {"sampleRate": 960},
    },
    {
        "type": "EXECUTABLE",
        "executable": "node /usr/share/engines/worker-scripts/WebSocket.js",
        "config": {"port": 36006},
    },
]
pipes = [{"source": 0, "destination": 1}]

# 3. Create and start the stream
resp = create_stream(target.ip_address, nodes, pipes)
stream_id = resp["id"]
start_stream(target.ip_address, stream_id)

# 4. Connect to ws://<target.ip_address>:36006 to receive data (e.g. with examples/websocket_client.py)
```

---

## Consuming data (WebSocket)

Connect to the stream’s WebSocket endpoint, receive binary messages, and decode them as **Protocol Buffer** `TimeSeriesPacket`:

```python
import asyncio
import websockets
from proto.packets_pb2 import TimeSeriesPacket

async def consume_data(ip, port):
    uri = f"ws://{ip}:{port}"
    async with websockets.connect(uri) as websocket:
        while True:
            # 1. Receive binary message
            message = await websocket.recv()

            # 2. Decode Protobuf
            packet = TimeSeriesPacket()
            packet.ParseFromString(message)

            # 3. Process data
            # Data layout: [Channel][Sample]. Reshape if needed.
            if packet.channels:
                num_samples = len(packet.channels[0].values)
                num_channels = len(packet.channels)

                print(f"Received packet: {num_channels} channels x {num_samples} samples")

                # Access raw values: packet.channels[channel_index].values[sample_index]
                # Example: value at channel 0, sample 0
                # value = packet.channels[0].values[0]
                # Reshape to time-major (list of samples; each sample = list of channel values):
                # time_major = [[ch.values[i] for ch in packet.channels] for i in range(num_samples)]

asyncio.run(consume_data(target.ip_address, 36006))
```

- **Data layout:** channel-major — `packet.channels[channel_index].values[sample_index]`.
- **Reshape to time-major:** one list per time sample, each element is all channel values at that time.

The script **examples/websocket_client.py** uses this pattern (see `consume_data`) and adds config, duration, and throttled printing.

---

## Workflow

| Step | Action | What you use |
|------|--------|----------------|
| 1 | **Discover** | `discover()` — UDP broadcast, returns list of `DiscoveredHeadset` |
| 2 | **Create stream** | `create_stream(ip, nodes, pipes)` — Define pipeline on device |
| 3 | **Start stream** | `start_stream(ip, stream_id)` — Begin data flow |
| 4 | **Consume data** | WebSocket client (e.g. `examples/websocket_client.py`) + `proto.packets_pb2.TimeSeriesPacket` |
| 5 | **Stop & cleanup** | `stop_stream(ip, stream_id)` then `kill_stream(ip, stream_id)` |

---

## Example Scripts

All examples are run from the **project root** (the directory that contains `examples/` and `instinct_discovery/`).

| Script | Description | Usage |
|--------|-------------|--------|
| **basic_discovery.py** | Discovers devices and prints name, IP, model, version, capabilities, channels | `python examples/basic_discovery.py` |
| **stream_management.py** | Full lifecycle: discover → create stream → start → run WebSocket client 10s → stop → kill | `python examples/stream_management.py` |
| **websocket_client.py** | Connects to an existing stream’s WebSocket (port 36006), decodes and prints packets | `python examples/websocket_client.py` |

- **stream_management.py** is the best way to verify your setup and see live data.
- **websocket_client.py** expects a stream already running (e.g. from `stream_management.py` or your own script). It reads `config.json` for `headset.ip_address` if present.

---

## Configuration

Optional `config.json` in the project root:

```json
{
  "headset": {
    "ip_address": "192.168.1.100",
    "port": 42069
  }
}
```

- `ip_address` — Used by `websocket_client.py` when not using discovery.
- `port` — Device HTTP API port (default `42069`). Omit to use default.

---

## API Overview

- **Discovery:** `discover(timeout=3.0, discovery_port=48010, debug=False)` → `List[DiscoveredHeadset]`
- **Streams:** `create_stream()`, `start_stream()`, `stop_stream()`, `kill_stream()` — see [Developer documentation](#developer-documentation) for full signatures and parameters.
- **Types:** `DiscoveredHeadset`, `DiscoveryResponse`, `HeadsetCapabilities`, `DiscoveryChannel` from `instinct_discovery`; `TimeSeriesPacket` (and related) from `proto.packets_pb2`.

Exceptions: `StreamError`, `StreamCreationError`, `StreamOperationError` from `instinct_discovery`.

---

## Developer Documentation

Full API reference, workflow guide, data format (Protocol Buffers), and **downloadable example scripts** are in the static docs site.

### View the docs

1. **Open in a browser (file):**  
   Open **[docs/index.html](docs/index.html)** directly in your browser (double‑click or drag into Chrome/Firefox/Safari).

2. **Or serve locally:**  
   From the project root:
   ```bash
   python -m http.server 8000
   ```
   Then go to: **http://localhost:8000/docs/index.html**

The docs include:

- Getting started and installation  
- Workflow guide (Discover → Create/Start → Consume → Cleanup)  
- **Discovery API** and **Stream API** (parameters, returns, examples)  
- **Data types** (`DiscoveredHeadset`, `DiscoveryResponse`, etc.)  
- **Data format** (WebSocket, `TimeSeriesPacket`, channel/sample layout)  
- **Example scripts** with download links and full source on the page  

Use **[docs/index.html](docs/index.html)** as the main reference for integration details.

---

## Project Structure

```
.
├── README.md                 # This file
├── requirements.txt          # Python dependencies
├── config.json              # Optional device config (ip_address, port)
├── docs/
│   ├── index.html           # Developer documentation (open this for full reference)
│   ├── styles.css
│   └── assets/
├── examples/
│   ├── basic_discovery.py   # Discovery only
│   ├── stream_management.py # Full stream lifecycle + WebSocket client
│   └── websocket_client.py  # Standalone WebSocket consumer
├── instinct_discovery/      # SDK package
│   ├── __init__.py          # Public API
│   ├── discovery.py         # discover()
│   ├── streams.py           # create_stream, start_stream, stop_stream, kill_stream
│   └── types.py             # DiscoveredHeadset, DiscoveryResponse, etc.
└── proto/
    ├── packets.proto        # Protocol Buffer schema
    └── packets_pb2.py       # Generated Python types (TimeSeriesPacket, etc.)
```

---

## License

ISC License — Nexstem India Private Limited.  
Anthriq device integration for internal and external developers.

"""
Stream management for Instinct headsets.

This module provides functions to create, start, stop, and delete streams
on Instinct headsets using the streams API.
"""

import json
import uuid
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class StreamError(Exception):
    """Base exception for stream operations."""
    pass


class StreamCreationError(StreamError):
    """Raised when stream creation fails."""
    pass


class StreamOperationError(StreamError):
    """Raised when stream operations (start/stop/kill) fail."""
    pass


def _make_request(
    url: str,
    method: str = "GET",
    data: Optional[Dict[str, Any]] = None,
    timeout: float = 10.0,
) -> Dict[str, Any]:
    """
    Make an HTTP request to the headset API.

    Args:
        url: The full URL to request
        method: HTTP method (GET, POST, DELETE)
        data: Optional JSON data to send
        timeout: Request timeout in seconds

    Returns:
        Response data as dictionary

    Raises:
        StreamError: If the request fails
    """
    try:
        headers = {
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "User-Agent": "instinct-python-sdk/1.5.1",
        }

        request_data = None
        if data:
            request_data = json.dumps(data).encode("utf-8")

        req = Request(url, data=request_data, headers=headers, method=method)

        with urlopen(req, timeout=timeout) as response:
            response_data = response.read().decode("utf-8")
            if response_data:
                return json.loads(response_data)
            return {}

    except HTTPError as e:
        error_body = e.read().decode("utf-8") if e.fp else "Unknown error"
        raise StreamOperationError(
            f"HTTP {e.code}: {e.reason}. {error_body}"
        ) from e
    except URLError as e:
        raise StreamError(f"Network error: {e.reason}") from e
    except json.JSONDecodeError as e:
        raise StreamError(f"Invalid JSON response: {e}") from e
    except Exception as e:
        raise StreamError(f"Unexpected error: {e}") from e


def create_stream(
    ip_address: str,
    nodes: List[Dict[str, Any]],
    pipes: List[Dict[str, Any]],
    stream_id: Optional[str] = None,
    meta: Optional[Dict[str, Any]] = None,
    port: int = 42069,
    timeout: float = 10.0,
) -> Dict[str, Any]:
    """
    Create a new stream on the headset.

    Args:
        ip_address: IP address of the headset
        nodes: List of node configurations (IDs will be auto-generated if not provided)
        pipes: List of pipe configurations connecting nodes (IDs will be auto-generated if not provided)
        stream_id: Optional unique identifier for the stream (UUID auto-generated if not provided)
        meta: Optional metadata for the stream
        port: HTTP API port (default: 42069)
        timeout: Request timeout in seconds (default: 10.0)

    Returns:
        Response data from the API containing the created stream information

    Raises:
        StreamCreationError: If stream creation fails

    Example:
        >>> nodes = [
        ...     {
        ...         "type": "EXECUTABLE",
        ...         "executable": "eeg_source",
        ...         "config": {"sampleRate": 960}
        ...     }
        ... ]
        >>> pipes = [
        ...     {"source": "<node_id>", "destination": "<node_id>"}
        ... ]
        >>> create_stream("192.168.1.100", nodes, pipes)
    """
    url = f"http://{ip_address}:{port}/streams/streams/"

    # Auto-generate stream ID if not provided
    if stream_id is None:
        stream_id = str(uuid.uuid4())

    # Auto-generate node IDs if not provided and update pipes with node IDs
    node_id_map = {}  # Map original node index to generated ID
    processed_nodes = []
    
    for i, node in enumerate(nodes):
        if "id" not in node:
            node_id = str(uuid.uuid4())
            node_id_map[i] = node_id
        else:
            node_id = node["id"]
            node_id_map[i] = node_id
        
        # Create a copy of the node with the ID
        node_copy = node.copy()
        node_copy["id"] = node_id
        processed_nodes.append(node_copy)

    # Auto-generate pipe IDs and ensure source/destination references are correct
    processed_pipes = []
    for pipe in pipes:
        pipe_copy = pipe.copy()
        
        # If source/destination are indices, convert them to node IDs
        if isinstance(pipe.get("source"), int):
            pipe_copy["source"] = node_id_map[pipe["source"]]
        if isinstance(pipe.get("destination"), int):
            pipe_copy["destination"] = node_id_map[pipe["destination"]]
        
        # Auto-generate pipe ID if not provided
        if "id" not in pipe_copy:
            pipe_copy["id"] = str(uuid.uuid4())
        
        processed_pipes.append(pipe_copy)

    stream_config = {
        "id": stream_id,
        "nodes": processed_nodes,
        "pipes": processed_pipes,
    }

    if meta:
        stream_config["meta"] = meta

    try:
        response = _make_request(url, method="POST", data=stream_config, timeout=timeout)
        # Ensure stream_id is in the response for easy access
        if isinstance(response, dict):
            response["id"] = stream_id
        return response
    except StreamError as e:
        raise StreamCreationError(f"Failed to create stream: {e}") from e


def start_stream(
    ip_address: str,
    stream_id: str,
    port: int = 42069,
    timeout: float = 10.0,
) -> Dict[str, Any]:
    """
    Start a stream on the headset.

    Args:
        ip_address: IP address of the headset
        stream_id: Unique identifier of the stream to start
        port: HTTP API port (default: 42069)
        timeout: Request timeout in seconds (default: 10.0)

    Returns:
        Response data from the API

    Raises:
        StreamOperationError: If starting the stream fails

    Example:
        >>> start_stream("192.168.1.100", "718a095f-2e32-4aff-9825-8e74b835ead7")
    """
    url = f"http://{ip_address}:{port}/streams/streams/{stream_id}/signal"

    try:
        response = _make_request(
            url, method="POST", data={"signal": "start"}, timeout=timeout
        )
        return response
    except StreamError as e:
        raise StreamOperationError(f"Failed to start stream: {e}") from e


def stop_stream(
    ip_address: str,
    stream_id: str,
    port: int = 42069,
    timeout: float = 10.0,
) -> Dict[str, Any]:
    """
    Stop a running stream on the headset.

    Args:
        ip_address: IP address of the headset
        stream_id: Unique identifier of the stream to stop
        port: HTTP API port (default: 42069)
        timeout: Request timeout in seconds (default: 10.0)

    Returns:
        Response data from the API

    Raises:
        StreamOperationError: If stopping the stream fails

    Example:
        >>> stop_stream("192.168.1.100", "718a095f-2e32-4aff-9825-8e74b835ead7")
    """
    url = f"http://{ip_address}:{port}/streams/streams/{stream_id}/signal"

    try:
        response = _make_request(
            url, method="POST", data={"signal": "stop"}, timeout=timeout
        )
        return response
    except StreamError as e:
        raise StreamOperationError(f"Failed to stop stream: {e}") from e


def kill_stream(
    ip_address: str,
    stream_id: str,
    port: int = 42069,
    timeout: float = 10.0,
) -> None:
    """
    Delete (kill) a stream on the headset.

    Args:
        ip_address: IP address of the headset
        stream_id: Unique identifier of the stream to delete
        port: HTTP API port (default: 42069)
        timeout: Request timeout in seconds (default: 10.0)

    Raises:
        StreamOperationError: If deleting the stream fails

    Example:
        >>> kill_stream("192.168.1.100", "718a095f-2e32-4aff-9825-8e74b835ead7")
    """
    url = f"http://{ip_address}:{port}/streams/streams/{stream_id}"

    try:
        _make_request(url, method="DELETE", timeout=timeout)
    except StreamError as e:
        raise StreamOperationError(f"Failed to delete stream: {e}") from e

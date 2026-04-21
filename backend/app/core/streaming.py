"""WebSocket connection management for real-time streaming."""
from typing import Dict, List
from fastapi import WebSocket

from app.events.event_types import BaseEvent


class StreamManager:
    """Manager for WebSocket connections and broadcasting."""
    
    def __init__(self):
        """Initialize stream manager."""
        self.connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, run_id: str, websocket: WebSocket) -> None:
        """
        Add a WebSocket connection for a run.
        
        Args:
            run_id: Run identifier
            websocket: WebSocket connection
        """
        await websocket.accept()
        
        if run_id not in self.connections:
            self.connections[run_id] = []
        
        self.connections[run_id].append(websocket)
        print(f"[StreamManager] Client connected to run {run_id}")
    
    async def disconnect(self, run_id: str, websocket: WebSocket) -> None:
        """
        Remove a WebSocket connection.
        
        Args:
            run_id: Run identifier
            websocket: WebSocket connection
        """
        if run_id in self.connections:
            if websocket in self.connections[run_id]:
                self.connections[run_id].remove(websocket)
            
            if not self.connections[run_id]:
                del self.connections[run_id]
        
        print(f"[StreamManager] Client disconnected from run {run_id}")
    
    async def broadcast(self, run_id: str, event: BaseEvent) -> None:
        """
        Broadcast an event to all connected clients for a run.
        
        Args:
            run_id: Run identifier
            event: Event to broadcast
        """
        if run_id not in self.connections:
            return
        
        message = event.model_dump_json()
        
        disconnected = []
        for websocket in self.connections[run_id]:
            try:
                await websocket.send_text(message)
            except Exception as e:
                print(f"[StreamManager] Error sending to client: {e}")
                disconnected.append(websocket)
        
        for websocket in disconnected:
            await self.disconnect(run_id, websocket)
    
    async def send_to_run(self, run_id: str, message: dict) -> None:
        """
        Send a raw message to all clients for a run.
        
        Args:
            run_id: Run identifier
            message: Message dictionary
        """
        if run_id not in self.connections:
            return
        
        import json
        message_json = json.dumps(message)
        
        disconnected = []
        for websocket in self.connections[run_id]:
            try:
                await websocket.send_text(message_json)
            except Exception as e:
                print(f"[StreamManager] Error sending to client: {e}")
                disconnected.append(websocket)
        
        for websocket in disconnected:
            await self.disconnect(run_id, websocket)
    
    def get_connection_count(self, run_id: str) -> int:
        """
        Get number of active connections for a run.
        
        Args:
            run_id: Run identifier
            
        Returns:
            Number of connections
        """
        return len(self.connections.get(run_id, []))


stream_manager = StreamManager()

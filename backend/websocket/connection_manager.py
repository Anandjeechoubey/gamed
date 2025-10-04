from fastapi import WebSocket
from typing import Dict, List
import json
import asyncio


class ConnectionManager:
    """Manages WebSocket connections for multiplayer sessions"""
    
    def __init__(self):
        # session_id -> player_id -> WebSocket
        self.active_connections: Dict[str, Dict[str, WebSocket]] = {}
        self._lock = asyncio.Lock()
    
    async def connect(self, session_id: str, player_id: str, websocket: WebSocket):
        """Accept and register a new WebSocket connection"""
        await websocket.accept()
        
        async with self._lock:
            if session_id not in self.active_connections:
                self.active_connections[session_id] = {}
            
            self.active_connections[session_id][player_id] = websocket
    
    async def disconnect(self, session_id: str, player_id: str):
        """Remove a WebSocket connection"""
        async with self._lock:
            if session_id in self.active_connections:
                if player_id in self.active_connections[session_id]:
                    del self.active_connections[session_id][player_id]
                
                # Clean up empty sessions
                if not self.active_connections[session_id]:
                    del self.active_connections[session_id]
    
    async def send_personal_message(self, message: dict, session_id: str, player_id: str):
        """Send a message to a specific player"""
        websocket = None
        async with self._lock:
            if session_id in self.active_connections:
                if player_id in self.active_connections[session_id]:
                    websocket = self.active_connections[session_id][player_id]
        
        if websocket:
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                print(f"Error sending personal message to player {player_id}: {e}")
                await self.disconnect(session_id, player_id)
    
    async def broadcast_to_session(self, message: dict, session_id: str):
        """Broadcast a message to all players in a session"""
        async with self._lock:
            if session_id not in self.active_connections:
                return
            
            # Create a copy of the items to iterate safely
            connections = list(self.active_connections[session_id].items())
        
        # Send messages outside the lock to avoid blocking
        disconnected = []
        for player_id, websocket in connections:
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                print(f"Error sending to player {player_id}: {e}")
                disconnected.append(player_id)
        
        # Clean up disconnected clients
        if disconnected:
            async with self._lock:
                for player_id in disconnected:
                    if session_id in self.active_connections:
                        if player_id in self.active_connections[session_id]:
                            del self.active_connections[session_id][player_id]
                
                # Clean up empty sessions
                if session_id in self.active_connections and not self.active_connections[session_id]:
                    del self.active_connections[session_id]
    
    def get_session_player_count(self, session_id: str) -> int:
        """Get number of connected players in a session"""
        if session_id in self.active_connections:
            return len(self.active_connections[session_id])
        return 0


# Global connection manager instance
manager = ConnectionManager()

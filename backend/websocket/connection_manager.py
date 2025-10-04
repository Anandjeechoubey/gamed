from fastapi import WebSocket
from typing import Dict, List
import json


class ConnectionManager:
    """Manages WebSocket connections for multiplayer sessions"""
    
    def __init__(self):
        # session_id -> player_id -> WebSocket
        self.active_connections: Dict[str, Dict[str, WebSocket]] = {}
    
    async def connect(self, session_id: str, player_id: str, websocket: WebSocket):
        """Accept and register a new WebSocket connection"""
        await websocket.accept()
        
        if session_id not in self.active_connections:
            self.active_connections[session_id] = {}
        
        self.active_connections[session_id][player_id] = websocket
    
    def disconnect(self, session_id: str, player_id: str):
        """Remove a WebSocket connection"""
        if session_id in self.active_connections:
            if player_id in self.active_connections[session_id]:
                del self.active_connections[session_id][player_id]
            
            # Clean up empty sessions
            if not self.active_connections[session_id]:
                del self.active_connections[session_id]
    
    async def send_personal_message(self, message: dict, session_id: str, player_id: str):
        """Send a message to a specific player"""
        if session_id in self.active_connections:
            if player_id in self.active_connections[session_id]:
                websocket = self.active_connections[session_id][player_id]
                await websocket.send_text(json.dumps(message))
    
    async def broadcast_to_session(self, message: dict, session_id: str):
        """Broadcast a message to all players in a session"""
        if session_id in self.active_connections:
            disconnected = []
            
            for player_id, websocket in self.active_connections[session_id].items():
                try:
                    await websocket.send_text(json.dumps(message))
                except Exception as e:
                    print(f"Error sending to player {player_id}: {e}")
                    disconnected.append(player_id)
            
            # Clean up disconnected clients
            for player_id in disconnected:
                self.disconnect(session_id, player_id)
    
    def get_session_player_count(self, session_id: str) -> int:
        """Get number of connected players in a session"""
        if session_id in self.active_connections:
            return len(self.active_connections[session_id])
        return 0


# Global connection manager instance
manager = ConnectionManager()

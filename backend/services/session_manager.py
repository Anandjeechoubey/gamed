import uuid
from typing import Dict, Optional
from models import GameSession, Player, PlayerStatus


class SessionManager:
    """Manages game sessions in memory (can be extended to use Redis)"""
    
    def __init__(self):
        self.sessions: Dict[str, GameSession] = {}
    
    def create_session(self, host_name: str, max_players: int = 6) -> GameSession:
        """Create a new game session"""
        session_id = str(uuid.uuid4())[:8]  # Short session code
        host_id = str(uuid.uuid4())
        
        host = Player(
            id=host_id,
            name=host_name,
            status=PlayerStatus.WAITING
        )
        
        session = GameSession(
            id=session_id,
            host_id=host_id,
            players=[host],
            max_players=max_players
        )
        
        self.sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[GameSession]:
        """Get a session by ID"""
        return self.sessions.get(session_id)
    
    def join_session(self, session_id: str, player_name: str) -> tuple[Optional[GameSession], Optional[Player]]:
        """Add a player to an existing session"""
        session = self.get_session(session_id)
        
        if not session:
            return None, None
        
        if session.status != "waiting":
            return None, None
        
        player_id = str(uuid.uuid4())
        player = Player(
            id=player_id,
            name=player_name,
            status=PlayerStatus.WAITING
        )
        
        if not session.add_player(player):
            return None, None
        
        return session, player
    
    def update_session(self, session: GameSession):
        """Update a session in storage"""
        self.sessions[session.id] = session
    
    def remove_player(self, session_id: str, player_id: str) -> bool:
        """Remove a player from a session"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.players = [p for p in session.players if p.id != player_id]
        
        # If host leaves, end the session or assign new host
        if player_id == session.host_id:
            if session.players:
                session.host_id = session.players[0].id
            else:
                del self.sessions[session_id]
                return True
        
        return True


# Global session manager instance
session_manager = SessionManager()

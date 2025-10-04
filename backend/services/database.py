import sqlite3
import os
import json
from typing import Optional, List, Dict, Any
from datetime import datetime
from contextlib import contextmanager

class DatabaseManager:
    """SQLite database manager for users and game history"""
    
    def __init__(self, db_path: str = "gamed.db"):
        self.db_path = db_path
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def init_database(self):
        """Initialize database with required tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    handle TEXT UNIQUE NOT NULL,
                    display_name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    last_login TEXT NOT NULL
                )
            """)
            
            # Games table - stores completed games
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS games (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT UNIQUE NOT NULL,
                    host_handle TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    completed_at TEXT,
                    world_content TEXT,
                    campaign_content TEXT,
                    events_json TEXT,
                    FOREIGN KEY (host_handle) REFERENCES users(handle)
                )
            """)
            
            # Game participants table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS game_participants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    game_id INTEGER NOT NULL,
                    user_handle TEXT NOT NULL,
                    character_name TEXT,
                    joined_at TEXT NOT NULL,
                    FOREIGN KEY (game_id) REFERENCES games(id),
                    FOREIGN KEY (user_handle) REFERENCES users(handle)
                )
            """)
            
            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_games_host ON games(host_handle)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_participants_user ON game_participants(user_handle)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_participants_game ON game_participants(game_id)")
            
            conn.commit()
            print(f"Database initialized at {self.db_path}")
    
    # User management
    def create_user(self, handle: str, display_name: str) -> Optional[Dict[str, Any]]:
        """Create a new user"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                now = datetime.now().isoformat()
                cursor.execute(
                    "INSERT INTO users (handle, display_name, created_at, last_login) VALUES (?, ?, ?, ?)",
                    (handle, display_name, now, now)
                )
                return {
                    "handle": handle,
                    "display_name": display_name,
                    "created_at": now
                }
        except sqlite3.IntegrityError:
            return None
    
    def get_user(self, handle: str) -> Optional[Dict[str, Any]]:
        """Get user by handle"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE handle = ?", (handle,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    def update_last_login(self, handle: str):
        """Update user's last login timestamp"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET last_login = ? WHERE handle = ?",
                (datetime.now().isoformat(), handle)
            )
    
    # Game management
    def create_game(self, session_id: str, host_handle: str) -> int:
        """Create a new game record"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO games (session_id, host_handle, status, created_at)
                   VALUES (?, ?, ?, ?)""",
                (session_id, host_handle, "active", datetime.now().isoformat())
            )
            return cursor.lastrowid
    
    def add_participant(self, session_id: str, user_handle: str):
        """Add a participant to a game"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Get game_id
            cursor.execute("SELECT id FROM games WHERE session_id = ?", (session_id,))
            row = cursor.fetchone()
            if row:
                game_id = row["id"]
                cursor.execute(
                    """INSERT INTO game_participants (game_id, user_handle, joined_at)
                       VALUES (?, ?, ?)""",
                    (game_id, user_handle, datetime.now().isoformat())
                )
    
    def update_game(self, session_id: str, world_content: Optional[str] = None,
                   campaign_content: Optional[str] = None, events_json: Optional[str] = None,
                   status: Optional[str] = None):
        """Update game information"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            updates = []
            params = []
            
            if world_content is not None:
                updates.append("world_content = ?")
                params.append(world_content)
            
            if campaign_content is not None:
                updates.append("campaign_content = ?")
                params.append(campaign_content)
            
            if events_json is not None:
                updates.append("events_json = ?")
                params.append(events_json)
            
            if status is not None:
                updates.append("status = ?")
                params.append(status)
                if status == "completed":
                    updates.append("completed_at = ?")
                    params.append(datetime.now().isoformat())
            
            if updates:
                params.append(session_id)
                query = f"UPDATE games SET {', '.join(updates)} WHERE session_id = ?"
                cursor.execute(query, params)
    
    def update_participant_character(self, session_id: str, user_handle: str, character_name: str):
        """Update participant's character name"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE game_participants 
                   SET character_name = ?
                   WHERE game_id = (SELECT id FROM games WHERE session_id = ?)
                   AND user_handle = ?""",
                (character_name, session_id, user_handle)
            )
    
    def get_user_games(self, user_handle: str) -> List[Dict[str, Any]]:
        """Get all games for a user (as host or participant)"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get games where user is host or participant
            cursor.execute("""
                SELECT DISTINCT g.*, 
                       (SELECT COUNT(*) FROM game_participants WHERE game_id = g.id) as participant_count
                FROM games g
                LEFT JOIN game_participants gp ON g.id = gp.game_id
                WHERE g.host_handle = ? OR gp.user_handle = ?
                ORDER BY g.created_at DESC
            """, (user_handle, user_handle))
            
            games = []
            for row in cursor.fetchall():
                game = dict(row)
                
                # Get participants for this game
                cursor.execute("""
                    SELECT user_handle, character_name, joined_at
                    FROM game_participants
                    WHERE game_id = ?
                """, (game["id"],))
                
                game["participants"] = [dict(p) for p in cursor.fetchall()]
                games.append(game)
            
            return games
    
    def get_game_by_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get game details by session ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM games WHERE session_id = ?", (session_id,))
            row = cursor.fetchone()
            if row:
                game = dict(row)
                
                # Get participants
                cursor.execute("""
                    SELECT user_handle, character_name, joined_at
                    FROM game_participants
                    WHERE game_id = ?
                """, (game["id"],))
                
                game["participants"] = [dict(p) for p in cursor.fetchall()]
                return game
            return None


# Global database instance
db = DatabaseManager()

# Redis Persistence Implementation

## Overview
The game now uses Redis for persistent storage with complete event tracking. Every game session is stored in a single Redis key with full replay capability.

## Architecture

### Data Model

#### GameSession
- **Storage Key**: `game:session:{session_id}`
- **Format**: JSON (serialized Pydantic model)
- **Expiration**: 24 hours (auto-refreshed on updates)
- **Contents**:
  - All player data
  - World generation
  - Character selections
  - Campaign narrative
  - Complete event history

#### GameEvent
Each event in the game is tracked with:
- `event_id`: Unique identifier
- `timestamp`: When it occurred
- `event_type`: Type of event (see below)
- `actor_id`: Who triggered it (player or "system")
- `data`: Event-specific data (JSON)
- `llm_request`: Input sent to LLM (if applicable)
- `llm_response`: Response from LLM (if applicable)
- `llm_metadata`: Model info, tokens, etc.

## Event Types

### Game Flow Events
1. **session_created** - New game session created
2. **player_joined** - Player joins session
3. **player_disconnected** - Player leaves session
4. **host_transferred** - Host role transferred to another player
5. **session_ended** - Session terminated

### Content Generation Events
6. **world_generation_started** - Host triggers world generation
   - Stores: host input, full LLM prompt, world content
7. **characters_generated** - System generates characters
   - Stores: character count, character names
8. **character_selected** - Player selects/changes character
   - Stores: player, character details
9. **selections_locked** - Host locks character selections
   - Stores: all player-character pairings
10. **campaign_started** - Campaign generation complete
    - Stores: full campaign text, LLM prompt/response

## Redis Session Manager

### Key Methods

#### Storage Operations
```python
# Create session (auto-stores in Redis)
session = session_manager.create_session(host_name, max_players)

# Retrieve session
session = session_manager.get_session(session_id)

# Update session (call after any changes)
session_manager.update_session(session)
```

#### Event Tracking Helpers
```python
# Track world generation
session_manager.add_world_generation_event(
    session, host_input, world_content, num_characters
)

# Track character selection
session_manager.add_character_selection_event(
    session, player_id, character_id, character_name
)

# Track selections locked
session_manager.add_selections_locked_event(session)

# Track campaign generation
session_manager.add_campaign_generation_event(session, campaign)
```

#### Manual Event Addition
```python
# Add custom event directly to session
session.add_event(
    event_type="custom_event",
    actor_id=player_id,
    data={"key": "value"},
    llm_request="optional prompt",
    llm_response="optional response",
    llm_metadata={"model": "gemini-2.0-flash-exp"}
)
session_manager.update_session(session)
```

## Game Replay Capability

### Full Event Log
Every session has a complete chronological event log in `session.events[]`. This allows:
- **Debugging**: See exactly what happened and when
- **Analytics**: Track user behavior and LLM performance
- **Audit Trail**: Full transparency of game progression
- **Replay**: Reconstruct game state at any point

### Example Event Sequence
```json
[
  {
    "event_id": "abc123",
    "timestamp": "2025-01-04T19:00:00",
    "event_type": "session_created",
    "actor_id": "host-id",
    "data": {"host_name": "Alice", "max_players": 4}
  },
  {
    "event_id": "def456",
    "timestamp": "2025-01-04T19:01:00",
    "event_type": "player_joined",
    "actor_id": "player-id",
    "data": {"player_name": "Bob", "total_players": 2}
  },
  {
    "event_id": "ghi789",
    "timestamp": "2025-01-04T19:02:00",
    "event_type": "world_generation_started",
    "actor_id": "host-id",
    "data": {"host_input": "A cyberpunk dystopia..."},
    "llm_request": "Full prompt...",
    "llm_response": "Full world content...",
    "llm_metadata": {"model": "gemini-2.0-flash-exp"}
  }
]
```

## Configuration

### Environment Variables
Required in `.env`:
```bash
REDIS_URL=redis://localhost:6379
```

For production:
```bash
# With authentication
REDIS_URL=redis://:password@host:port

# Redis Cloud/External
REDIS_URL=redis://user:password@host:port/db
```

## Benefits

### Persistence
- ✅ Sessions survive server restarts
- ✅ Distributed deployment ready
- ✅ Auto-cleanup with TTL

### Complete Audit Trail
- ✅ Every action tracked
- ✅ All LLM interactions logged
- ✅ User inputs preserved
- ✅ Full game reconstruction possible

### Scalability
- ✅ Single Redis key per session (efficient)
- ✅ JSON serialization (portable)
- ✅ Event-sourcing pattern (extensible)

### Future Enhancements
- Game resume from any point
- Player session history
- Analytics dashboard
- A/B testing for prompts
- LLM performance monitoring

## Migration from In-Memory

Changed from:
```python
from services.session_manager import session_manager
```

To:
```python
from services.redis_session_manager import session_manager
```

All other code remains the same - drop-in replacement!

## Monitoring

### Check Session in Redis CLI
```bash
redis-cli
> GET game:session:abc123
> TTL game:session:abc123
> KEYS game:session:*
```

### Inspect Session
```python
session = session_manager.get_session(session_id)
print(f"Events: {len(session.events)}")
print(f"Last Updated: {session.last_updated}")
for event in session.events:
    print(f"{event.timestamp}: {event.event_type}")
```

## Storage Estimate

### Typical Session
- Session metadata: ~1 KB
- World content: ~10-50 KB
- Characters (4): ~5 KB
- Campaign: ~20-100 KB
- Events (20): ~10 KB
- **Total**: ~50-200 KB per session

With 24h TTL, storage scales linearly with active sessions.

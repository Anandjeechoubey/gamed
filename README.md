# D&D AI - Multiplayer Online Adventure Game

An AI-powered multiplayer Dungeons & Dragons experience where **Gemini-2.5-Pro** acts as your Dungeon Master. Create adventures, join friends, and explore AI-generated fantasy worlds together in real-time.

## Features

- 🎲 **AI Dungeon Master** - Powered by Gemini-2.5-Pro for dynamic storytelling
- 👥 **Multiplayer** - 2-6 players per session with real-time WebSocket sync
- 🎮 **Interactive Gameplay** - Respond via multiple choice or text input
- 🌐 **Web-Based** - No installation needed, play in your browser
- 🔄 **Real-time Updates** - See other players' actions instantly

## Tech Stack

### Backend
- **FastAPI** - High-performance Python web framework
- **WebSockets** - Real-time bidirectional communication
- **Gemini-2.5-Pro** - AI-powered Dungeon Master
- **Pydantic** - Data validation and settings management

### Frontend
- **Next.js 14** - React framework with App Router
- **TailwindCSS** - Modern utility-first CSS
- **TypeScript** - Type-safe development
- **Lucide React** - Beautiful icon library

## Project Structure

```
dndai/
├── backend/              # FastAPI backend
│   ├── main.py          # Application entry point
│   ├── models/          # Pydantic models
│   ├── services/        # Business logic (session, AI)
│   ├── websocket/       # WebSocket connection manager
│   └── requirements.txt # Python dependencies
│
├── frontend/            # Next.js frontend
│   ├── app/            # Next.js App Router pages
│   ├── components/     # React components
│   ├── lib/            # Utilities (API, WebSocket, types)
│   └── package.json    # Node dependencies
│
└── PRD.md              # Product Requirements Document
```

## Setup Instructions

### Prerequisites

- **Python 3.13+** (backend)
- **Node.js 18+** (frontend)
- **uv** (Python package manager)
- **Google Cloud Project** with Vertex AI enabled ([Setup Guide](backend/VERTEX_AI_SETUP.md))

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create and activate virtual environment with uv:
```bash
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:
```bash
uv pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
```

Edit `.env` and add your **Google Cloud Project details**:
```
GOOGLE_CLOUD_PROJECT=your-google-cloud-project-id
GOOGLE_CLOUD_LOCATION=us-central1
REDIS_URL=redis://localhost:6379
CORS_ORIGINS=http://localhost:3000
```

**📖 Important**: Follow the complete setup guide in [`backend/VERTEX_AI_SETUP.md`](backend/VERTEX_AI_SETUP.md) to configure Google Cloud authentication.

5. Start the backend server:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Create environment file:
```bash
# Create .env.local
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
echo "NEXT_PUBLIC_WS_URL=ws://localhost:8000" >> .env.local
```

4. Start the development server:
```bash
npm run dev
```

The app will be available at `http://localhost:3000`

## How to Play

### Starting a New Adventure

1. Open `http://localhost:3000` in your browser
2. Click **"Create New Adventure"**
3. Enter your name and set max players (2-6)
4. Share the generated **session code** with friends
5. Wait for players to join, then click **"Start Adventure"**

### Joining an Adventure

1. Get the session code from your friend
2. Click **"Join Existing Game"**
3. Enter the session code and your name
4. Wait for the host to start the game

### Gameplay

1. **Read the Narration** - The AI Dungeon Master sets the scene
2. **Make Your Choice** - Respond via multiple choice or text input
3. **Wait for Others** - All players submit their responses
4. **Story Continues** - The AI processes responses and advances the story
5. **Repeat** - Continue the adventure!

## API Endpoints

### REST API

- `POST /api/sessions/create` - Create a new game session
- `POST /api/sessions/join` - Join an existing session
- `GET /api/sessions/{session_id}` - Get session details
- `POST /api/sessions/{session_id}/start` - Start the game (host only)
- `POST /api/sessions/{session_id}/submit` - Submit player response

### WebSocket

- `WS /ws/{session_id}/{player_id}` - Real-time game updates

## Development

### Running Tests

Backend:
```bash
cd backend
pytest
```

Frontend:
```bash
cd frontend
npm test
```

### Building for Production

Backend:
```bash
cd backend
# Run with production settings
uvicorn main:app --host 0.0.0.0 --port 8000
```

Frontend:
```bash
cd frontend
npm run build
npm start
```

## Environment Variables

### Backend (`.env`)

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_CLOUD_PROJECT` | Google Cloud project ID | Required |
| `GOOGLE_CLOUD_LOCATION` | Vertex AI region | `us-central1` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379` |
| `CORS_ORIGINS` | Allowed CORS origins | `http://localhost:3000` |

### Frontend (`.env.local`)

| Variable | Description | Default |
|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | `http://localhost:8000` |
| `NEXT_PUBLIC_WS_URL` | WebSocket URL | `ws://localhost:8000` |

## Troubleshooting

### Backend Issues

**Problem**: `ModuleNotFoundError: No module named 'fastapi'`
- **Solution**: Make sure you activated the virtual environment: `source .venv/bin/activate`

**Problem**: `ValueError: GOOGLE_CLOUD_PROJECT not found`
- **Solution**: Add your Google Cloud project ID to the `.env` file and follow the setup guide in `backend/VERTEX_AI_SETUP.md`

**Problem**: Connection refused on port 8000
- **Solution**: Make sure the backend server is running: `uvicorn main:app --reload`

### Frontend Issues

**Problem**: `Module not found: Can't resolve '@/lib/api'`
- **Solution**: Run `npm install` to install dependencies

**Problem**: WebSocket connection failed
- **Solution**: Verify the backend is running and `NEXT_PUBLIC_WS_URL` is correct

**Problem**: API calls fail with CORS error
- **Solution**: Check `CORS_ORIGINS` in backend `.env` includes your frontend URL

## Future Enhancements

See [PRD.md](./PRD.md) for planned features:
- Dice mechanics and character sheets
- Persistent multi-session campaigns
- Rich world-building with maps and images
- Voice chat and AI narration (TTS)
- Player vs Player mechanics

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

MIT License - feel free to use this project for learning or building your own games!

## Credits

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Powered by [Google Gemini AI](https://deepmind.google/technologies/gemini/)
- UI components styled with [TailwindCSS](https://tailwindcss.com/)
- Icons from [Lucide](https://lucide.dev/)

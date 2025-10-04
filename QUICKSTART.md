# Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Setup Backend

```bash
# Go to backend directory
cd backend

# Create virtual environment and install dependencies
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
```

**Important**: Edit `backend/.env` and add your Gemini API key:
```
GEMINI_API_KEY=your_gemini_api_key_here
```

Get your API key from: https://makersuite.google.com/app/apikey

### Step 2: Setup Frontend

```bash
# Go to frontend directory (open new terminal)
cd frontend

# Install dependencies
npm install
```

### Step 3: Start Development Servers

**Option A: Use the startup script (recommended)**
```bash
# From project root
./start-dev.sh
```

**Option B: Manual start**

Terminal 1 (Backend):
```bash
cd backend
source .venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Terminal 2 (Frontend):
```bash
cd frontend
npm run dev
```

### Step 4: Play the Game!

1. Open http://localhost:3000 in your browser
2. Click "Create New Adventure"
3. Enter your name and click "Create"
4. Share the session code with friends
5. Once everyone joins, click "Start Adventure"
6. Enjoy your AI-powered D&D adventure!

## 🎮 How to Play

### Host a Game
1. **Create Adventure** → Enter your name → Get session code
2. **Share Code** with friends
3. **Start Adventure** when ready (need 2+ players)

### Join a Game
1. **Join Existing Game** → Enter session code and your name
2. Wait for host to start

### During Gameplay
- Read the AI Dungeon Master's narration
- Choose from multiple choice options OR type a custom response
- Wait for all players to submit
- The story continues based on everyone's choices!

## 🔧 Troubleshooting

**Backend won't start?**
- Check if `.venv` is activated: `source .venv/bin/activate`
- Verify `GEMINI_API_KEY` is set in `backend/.env`

**Frontend won't connect?**
- Make sure backend is running on port 8000
- Check `frontend/.env.local` has correct URLs

**WebSocket issues?**
- Verify both servers are running
- Check browser console for errors
- Try refreshing the page

## 📝 Notes

- **Minimum 2 players** required to start a game
- **Maximum 6 players** per session
- Sessions are stored **in-memory** (will reset on server restart)
- The AI generates unique stories based on player choices!

## 🎯 Next Steps

- Check out [README.md](./README.md) for detailed documentation
- Read [PRD.md](./PRD.md) to understand the game design
- Explore the code and customize your experience!

Happy adventuring! 🐉⚔️

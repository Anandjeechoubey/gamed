# 🎙️ ElevenLabs TTS Quick Start

## ⚡ 3-Minute Setup

### 1. Get API Key (1 min)

1. Go to [elevenlabs.io](https://elevenlabs.io) and sign up
2. Navigate to Profile → API Keys
3. Copy your API key (starts with `sk_`)

### 2. Add to Environment (30 sec)

```bash
cd frontend
echo "NEXT_PUBLIC_ELEVENLABS_API_KEY=sk_your_key_here" > .env.local
```

Replace `sk_your_key_here` with your actual API key.

### 3. Start Development Server (30 sec)

```bash
npm run dev
```

### 4. Test It! (1 min)

1. Open http://localhost:3000
2. Start or join a game
3. Generate a world
4. Begin campaign
5. 🎉 **Listen to the narration!**

## ✅ What's Already Set Up

- ✅ ElevenLabs SDK installed
- ✅ TTS client configured
- ✅ 8 D&D character voices ready
- ✅ Auto-play for scene descriptions
- ✅ Manual play for action narrations
- ✅ All components updated

## 🎮 How to Use

### Automatic Narration
**Scene descriptions auto-play when:**
- Starting a new scene
- Generating world description
- DM responds to actions

### Manual Control
**Click the play button (▶️) to:**
- Replay scene narration
- Hear action responses
- Test different voices

## 🔊 Voice Presets

| Character Type | Voice | Sound |
|---------------|-------|-------|
| 🎭 Narrator | Brian | Deep, authoritative |
| ⚔️ Hero | Bill | Strong, confident |
| 😈 Villain | Bella | Dark, mysterious |
| 🔮 Mysterious | Dorothy | Soft, enigmatic |
| 😊 Cheerful NPC | Gigi | Upbeat, friendly |
| 👴 Elderly | Arnold | Wise, older |
| 🗡️ Female Warrior | Charlotte | Strong female |
| ⚔️ Male Warrior | Bill | Powerful male |

## 💰 Free Tier Limits

- **10,000 characters/month**
- **~30-40 minutes of audio**
- Perfect for testing
- Upgrade to Starter ($5/month) for regular use

## 🐛 Troubleshooting

### Not Working?

```bash
# 1. Check .env.local exists
ls frontend/.env.local

# 2. Verify API key format
cat frontend/.env.local
# Should show: NEXT_PUBLIC_ELEVENLABS_API_KEY=sk_...

# 3. Restart server
cd frontend
npm run dev
```

### Still Issues?

- Check browser console (F12) for errors
- Verify API key is valid in ElevenLabs dashboard
- Check account has available quota

## 📖 Full Documentation

For detailed information, see:
- `ELEVENLABS_SETUP.md` - Complete setup guide
- `ELEVENLABS_IMPLEMENTATION.md` - Technical details

## 🎉 That's It!

You now have professional-quality TTS narration for your D&D game!

**Start a game and listen to the epic narration!** 🎲🎭

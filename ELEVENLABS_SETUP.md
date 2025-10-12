# ElevenLabs TTS Setup Guide

## Overview

Your D&D game now uses ElevenLabs TTS for high-quality, natural-sounding narration with multiple character voices.

## Setup Steps

### 1. Get ElevenLabs API Key

1. Go to [ElevenLabs](https://elevenlabs.io/)
2. Sign up for an account (free tier available)
3. Navigate to your profile settings
4. Copy your API key

### 2. Configure Environment Variables

Create a `.env.local` file in the `frontend/` directory:

```bash
cd frontend
touch .env.local
```

Add your API key:

```env
NEXT_PUBLIC_ELEVENLABS_API_KEY=your_api_key_here
```

### 3. Install Dependencies (Already Done)

```bash
npm install @elevenlabs/elevenlabs-js
```

### 4. Restart Development Server

```bash
npm run dev
```

## Voice Presets

The following D&D character voices are pre-configured:

| Preset | ElevenLabs Voice | Description |
|--------|------------------|-------------|
| `narrator` | Brian | Deep, authoritative narrator |
| `heroic` | Bill | Strong, confident hero |
| `villainous` | Bella | Dark, mysterious villain |
| `mysterious` | Dorothy | Soft, enigmatic voice |
| `cheerful` | Gigi | Upbeat, friendly NPC |
| `elderly` | Arnold | Wise, older character |
| `female_warrior` | Charlotte | Strong female warrior |
| `male_warrior` | Bill | Male warrior voice |

## Features

✅ **High-Quality Audio** - Natural-sounding voices
✅ **Fast Generation** - Uses `eleven_turbo_v2_5` model
✅ **Multiple Voices** - 8 pre-configured character voices
✅ **Streaming Support** - Efficient audio streaming
✅ **Auto-Play** - Scene descriptions play automatically
✅ **Manual Control** - Play/pause/stop controls

## Usage in Game

### Automatic Narration
Scene descriptions will automatically narrate when:
- Starting a new scene
- Generating world descriptions
- DM responses to actions

### Manual Controls
- **Play** - Click the play button to hear narration
- **Pause** - Pause during playback
- **Stop** - Stop and reset audio
- **Voice Settings** - Adjust voice and speed in settings

## Cost Estimation

ElevenLabs pricing (as of 2024):

- **Free Tier**: 10,000 characters/month (~30-40 minutes of audio)
- **Starter**: $5/month - 30,000 characters
- **Creator**: $22/month - 100,000 characters

### Typical Game Session Usage:
- **2-hour session**: ~5,000-8,000 characters
- **Monthly (4 sessions)**: ~20,000-32,000 characters
- **Recommended plan**: Starter ($5/month)

## API Key Security

⚠️ **Important**: 
- The API key is exposed in the browser (NEXT_PUBLIC_* variables)
- Set usage limits in ElevenLabs dashboard
- For production, consider using a backend proxy

## Troubleshooting

### "ElevenLabs API key not configured"
- Check `.env.local` exists in `frontend/` directory
- Verify variable name is `NEXT_PUBLIC_ELEVENLABS_API_KEY`
- Restart dev server after adding environment variables

### "TTS service unavailable"
- Verify API key is valid
- Check ElevenLabs dashboard for quota
- Ensure internet connection is active

### Audio not playing
- Check browser console for errors
- Verify browser audio permissions
- Try a different browser

### Slow audio generation
- Check ElevenLabs API status
- Using turbo model should be fast (~1-2 seconds)
- Large texts take longer (split into smaller chunks)

## Customization

### Change Voice for Specific Character

Edit `/frontend/lib/ttsClient.ts`:

```typescript
const VOICE_MAP: Record<string, string> = {
  narrator: "your-voice-id-here",
  // ... other voices
};
```

### Get Voice IDs

Use the ElevenLabs dashboard or API:

```typescript
const voices = await ttsClient.getVoices();
console.log(voices);
```

### Adjust Voice Settings

Modify in `ttsClient.ts`:

```typescript
voiceSettings: {
  stability: 0.5,        // 0-1, higher = more consistent
  similarityBoost: 0.75, // 0-1, higher = more like original
  style: 0.5,            // 0-1, style exaggeration
  useSpeakerBoost: true, // Enhance clarity
}
```

## Migration from Modal TTS

The old Modal-based TTS has been completely replaced with ElevenLabs. All components have been updated:

- ✅ `ttsClient.ts` - Now uses ElevenLabs SDK
- ✅ `useTTS.ts` - Compatible with new client
- ✅ `NarrationPlayer.tsx` - Works with new client
- ✅ `TTSControls.tsx` - Works with new client
- ✅ `page.tsx` - No changes needed

## Support

For issues:
1. Check [ElevenLabs Documentation](https://elevenlabs.io/docs)
2. Review browser console errors
3. Verify API key and quota in dashboard

## Next Steps

1. ✅ Add API key to `.env.local`
2. ✅ Restart dev server
3. ✅ Start a game and test narration
4. 🎮 Enjoy high-quality D&D narration!

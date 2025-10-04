# OpenAI DALL-E Image Generation Setup Guide

## Current Progress
✅ Installed `openai` package
✅ Switched from Vertex AI to OpenAI DALL-E

## Setup Steps

### 1. Get your OpenAI API Key

1. Go to https://platform.openai.com/api-keys
2. Sign in or create an account
3. Click "Create new secret key"
4. Copy the API key (starts with `sk-`)

### 2. Update your .env file

Add this line to `/Users/anandjeechoubey/dev/dndai/backend/.env`:

```env
OPENAI_API_KEY=sk-your-actual-api-key-here
```

### 3. Restart your backend server
```bash
cd /Users/anandjeechoubey/dev/dndai/backend
uvicorn main:app --reload --port 8000
```

## Implementation Details

### Models Used
- **DALL-E 3**: High quality image generation
- **Avatars**: 1024x1024 square images
- **Scene Backgrounds**: 1792x1024 landscape images
- **Item Icons**: 1024x1024 square images
- **Monster Portraits**: 1024x1024 square images

### Features
- Automatic download and conversion to bytes
- Error handling with fallback
- Detailed logging for debugging

## Cost Information

### DALL-E 3 Pricing (as of 2024)
- **Standard quality 1024x1024**: ~$0.040 per image
- **Standard quality 1792x1024**: ~$0.080 per image

### Cost Estimation
- Generating avatars for 6 characters: ~$0.24
- Each world generation: ~$0.24 (for character avatars)

**Recommendation**: Monitor usage at https://platform.openai.com/usage

## Troubleshooting

### If you get "Authentication failed" errors:
- Verify your API key is correct in `.env`
- Make sure the key starts with `sk-`
- Check if you have billing enabled: https://platform.openai.com/account/billing

### If you get "Rate limit" errors:
- OpenAI has rate limits based on your tier
- Free tier: 3 requests/min
- Paid tier: Higher limits based on usage
- The code includes automatic delays between requests (0.5s)

### If images fail to generate:
- Check OpenAI status: https://status.openai.com/
- Review error logs in the console
- Ensure prompts don't violate content policy

## Testing the Integration

Once setup is complete, when you generate a world in your D&D game:

1. Characters will be created
2. Avatar generation will start in the background
3. You'll see console logs: `"Asset Generator initialized with OpenAI DALL-E"`
4. For each character: `"Generated and sent avatar for [Character Name]"`
5. Avatars will appear in the frontend via WebSocket

## Alternative: Use DALL-E 2 (Cheaper)

If you want to reduce costs, you can modify the code to use DALL-E 2:

In `asset_generator.py`, change:
```python
model="dall-e-3"  # Change to "dall-e-2"
quality="standard"  # Remove this line for DALL-E 2
```

DALL-E 2 pricing: ~$0.020 per image (50% cheaper)

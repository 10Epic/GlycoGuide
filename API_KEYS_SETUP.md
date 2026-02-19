# GlycoGuide™ API Keys Setup Guide

## Current Status
✅ **System is running in MOCK/FALLBACK mode**
- All endpoints are functional with demo data
- No paid API credits required for testing
- Google Cloud Vision API is configured and active
- Fallback responses for A1C Analysis, Goal Planning, and Progress Tracking

## To Enable Full LLM Features

### 1. OpenAI API Key (for A1C Analysis - GPT-4)
**Purpose:** Medical report analysis and interpretation

**Setup Instructions:**
1. Go to https://platform.openai.com/api-keys
2. Sign up or log in to your OpenAI account
3. Create a new API key
4. Copy the key and add to `.env`:
   ```
   OPENAI_API_KEY=sk-...your-key-here...
   ```
5. Restart the backend server

**Estimated Cost:** ~$0.03-0.10 per A1C report analysis

### 2. Anthropic API Key (for Goal Planning - Claude)
**Purpose:** Creating personalized SMART goals and recommendations

**Setup Instructions:**
1. Go to https://console.anthropic.com/
2. Sign up or log in to your Anthropic account
3. Create a new API key
4. Copy the key and add to `.env`:
   ```
   ANTHROPIC_API_KEY=sk-ant-...your-key-here...
   ```
5. Restart the backend server

**Estimated Cost:** ~$0.01-0.05 per goal planning session

### 3. Google Gemini API Key (for Progress Tracking)
**Purpose:** Analytics and progress tracking recommendations

**Setup Instructions:**
1. Go to https://aistudio.google.com/apikey
2. Sign in with your Google account
3. Create a new API key
4. Copy the key and add to `.env`:
   ```
   GEMINI_API_KEY=...your-key-here...
   ```
5. Restart the backend server

**Note:** Google Gemini API has a free tier with reasonable limits

### 4. Google Cloud Vision API (Already Configured!)
**Status:** ✅ **Active and Working**
- Credentials: `C:\Users\drawa\AppData\Roaming\gcloud\application_default_credentials.json`
- Project: `glycoguide-vision-1768523756`
- Authentication: Application Default Credentials (ADC)

**Use:** Food image analysis with 91-92% confidence

## Environment Variables File Location
`C:\Users\drawa\Downloads\GLYCOGUIDE\.env`

## Testing Without API Keys
The system works perfectly for demonstrations:
- ✅ Frontend UI fully functional
- ✅ Demo endpoints return realistic sample data
- ✅ Google Vision API working for food detection
- ✅ Fallback analysis for A1C reports
- ✅ Mock goal planning and progress tracking

## Restarting Services
After adding API keys to `.env`, restart both servers:

```powershell
# Kill existing processes
Get-Process | Where-Object {$_.ProcessName -like "*python*"} | Stop-Process -Force

# Restart backend
python enhanced_glycoguide_api.py

# In another terminal, restart frontend
cd frontend
python -m http.server 3000
```

## API Reference
Once configured, the system provides:

- **A1C Analysis:** POST `/api/analyze-a1c` - Analyze medical reports
- **Goal Planning:** POST `/api/create-goals` - Generate personalized goals
- **Progress Tracking:** POST `/api/track-progress` - Track daily progress
- **Food Analysis:** POST `/api/analyze-meal` - Analyze food images with Vision API
- **Demo Data:** GET `/api/demo/*` - Sample endpoints for testing

## Support
For issues or questions, check:
1. Backend logs in the running terminal
2. Frontend browser console (F12)
3. System status: GET `/api/system/status`

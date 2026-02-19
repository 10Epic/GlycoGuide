# GlycoGuide™ - Quick Start Guide

## Your API Keys Status ✅

**All your API keys from `.env.local` are now ACTIVE!**

- ✅ **OpenAI GPT-4** - Ready for A1C analysis
- ✅ **Anthropic Claude** - Ready for goal planning  
- ✅ **Google Gemini** - Ready for progress tracking
- ✅ **Google Cloud Vision** - Ready for food detection

## Access the Application

### Frontend (User Interface)
```
URL: http://localhost:3000
```
- Dashboard with all features
- Upload A1C reports
- Analyze meal images
- Create and track goals
- View progress analytics

### Backend API (For Developers)
```
URL: http://localhost:8000
Docs: http://localhost:8000/docs
```
- Interactive Swagger documentation
- Try API endpoints directly
- See request/response examples

## What Works Now

1. **Meal Image Analysis**
   - Upload food photos
   - Google Vision detects items (91-92% confidence)
   - Returns nutritional info and A1C impact

2. **A1C Report Analysis**
   - Upload medical reports
   - GPT-4 analyzes medically
   - Extracts values and provides insights

3. **Goal Planning**
   - Claude generates personalized goals
   - Based on your A1C history
   - Includes timeline and milestones

4. **Progress Tracking**
   - Gemini tracks trends
   - Daily scoring system
   - Predictive insights

## Starting the System

### Terminal 1 - Backend
```powershell
cd C:\Users\drawa\Downloads\GLYCOGUIDE
python enhanced_glycoguide_api.py
```

### Terminal 2 - Frontend
```powershell
cd C:\Users\drawa\Downloads\GLYCOGUIDE\frontend
python -m http.server 3000
```

Then open: **http://localhost:3000**

## Stopping the System

```powershell
taskkill /F /IM python.exe
```

## Troubleshooting

### "Connection refused"
- Check both terminals are running
- Backend should show "Uvicorn running on http://0.0.0.0:8000"
- Frontend should show "Serving HTTP on :: port 3000"

### "API Key not found"
- Check `.env.local` file exists in project root
- Keys should start with: `sk-proj-` (OpenAI), `sk-ant-` (Anthropic), `AIza` (Gemini)
- Restart backend after editing `.env.local`

### "LLM Client not available"
- Ensure all packages installed: `pip list | grep "openai\|anthropic\|google"`
- Restart backend if packages were just installed

## Your Configuration

Location: `C:\Users\drawa\Downloads\GLYCOGUIDE\.env.local`

Contains:
- ✅ OpenAI API Key
- ✅ Anthropic API Key
- ✅ Google Gemini API Key
- ✅ Google Cloud Project ID
- ✅ Server ports and settings

**KEEP SAFE:** These keys have billing access - don't share publicly!

## API Usage Examples

### Analyze A1C Report
```bash
curl -X POST http://localhost:8000/api/analyze-a1c \
  -H "Content-Type: application/json" \
  -d '{"report_text": "A1C: 8.2%", "user_id": "user1"}'
```

### Analyze Meal Image
```bash
curl -X POST http://localhost:8000/api/analyze-meal \
  -F "file=@meal_photo.jpg"
```

### Get System Status
```bash
curl http://localhost:8000/api/system/status
```

### Get Demo Data
```bash
curl http://localhost:8000/api/demo/a1c-sample
```

## Cost Notes

**Approximate monthly costs** (light usage):
- OpenAI GPT-4: $0.50 - $5
- Anthropic Claude: $0.10 - $1
- Google Gemini: Free tier or $0.01 - $0.50

All have free trial credits!

## Next Steps

1. Open http://localhost:3000
2. Explore the dashboard
3. Upload a test image or A1C report
4. Watch the AI analyze it!
5. Create goals and track progress

---

**Version:** 2.0-capstone with Full AI Integration
**Status:** ✅ OPERATIONAL with Real LLMs
**Last Updated:** February 18, 2026

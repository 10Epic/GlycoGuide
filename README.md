# GlycoGuide™ - AI-Powered Meal Analysis & Glycemic Tracking System

![GlycoGuide](https://img.shields.io/badge/GlycoGuide-v2.0-blue)
![Python](https://img.shields.io/badge/Python-3.11+-green)
![FastAPI](https://img.shields.io/badge/FastAPI-Latest-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 🌟 Overview

**GlycoGuide** is an advanced AI-powered meal analysis system that uses multi-LLM orchestration and Google Cloud Vision API to analyze meal images, calculate glycemic impact, and provide personalized dietary recommendations for blood glucose management.

### Key Features

✨ **Smart Food Detection**
- Google Cloud Vision API integration for accurate food identification
- Real-time image processing with base64 encoding support
- High-confidence food detection with detailed nutritional breakdown

🤖 **Multi-LLM Orchestration**
- OpenAI GPT-4 integration
- Anthropic Claude support
- Google Gemini deployment
- Intelligent agent routing and fallback mechanisms

📊 **Advanced Nutrition Analysis**
- Glycemic Index (GI) calculation per food item
- Glycemic Load (GL) computation
- Macro-nutrient breakdown (carbs, protein, fat, fiber)
- Blood glucose impact prediction
- Meal composition analysis

💡 **AI-Powered Intelligence**
- Vision Agent: Food detection and categorization
- Nutrition Agent: Macro/micro nutrient analysis
- Recommendation Agent: Personalized dietary suggestions
- A1C Analysis Agent: Blood glucose trend evaluation
- Goal Planning Agent: Long-term health objective tracking
- Progress Tracking Agent: Achievement monitoring

📈 **Patient Management**
- A1C Level tracking and history
- Glucose monitoring integration
- Personalized meal recommendations
- Health goals management
- Progress visualization
- Doctor notes and insights

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Google Cloud Vision API credentials
- OpenAI, Anthropic, or Google Gemini API keys
- Virtual environment (recommended)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/10Epic/GlycoGuide.git
cd GlycoGuide
```

2. **Create virtual environment**
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# or: source .venv/bin/activate  # macOS/Linux
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
# Copy example env file
cp .env.example .env.local

# Add your API keys to .env.local:
# - OPENAI_API_KEY
# - ANTHROPIC_API_KEY
# - GOOGLE_API_KEY
# - GOOGLE_VISION_CREDENTIALS (path to credentials.json)
```

5. **Configure Google Cloud Vision**
- Download credentials from Google Cloud Console
- Place `credentials.json` in the `credentials/` directory
- Update path in `.env.local`

6. **Run the servers**
```bash
# Terminal 1: Start backend API (port 8001)
python enhanced_glycoguide_api.py

# Terminal 2: Start frontend (port 3000)
cd frontend
python -m http.server 3000
```

7. **Access the application**
- Frontend: http://localhost:3000
- API Docs: http://localhost:8001/docs
- Health Check: http://localhost:8001/api/health

## 📁 Project Structure

```
GlycoGuide/
├── agents/                          # AI Agent implementations
│   ├── vision_agent.py             # Google Vision API integration
│   ├── nutrition_agent.py          # Nutrition analysis
│   ├── recommendation_agent.py     # Meal recommendations
│   ├── a1c_analysis_agent.py      # Blood glucose tracking
│   ├── goal_planning_agent.py     # Health goal planning
│   ├── progress_tracking_agent.py # Progress monitoring
│   ├── enhanced_orchestrator_agent.py # Multi-agent coordination
│   └── orchestrator_agent.py       # Legacy orchestrator
│
├── config/                          # Configuration files
│   ├── environment.py              # Environment setup
│   └── llm_config.py              # LLM configuration
│
├── database/                        # Database layer
│   └── glycoguide_db.py           # SQLite operations
│
├── credentials/                     # API credentials (gitignored)
│   └── credentials.json            # Google Cloud Vision
│
├── frontend/                        # Web interface
│   └── index.html                  # Single-page application
│
├── data/                           # Data files
│   └── glycoguide.db              # SQLite database
│
├── enhanced_glycoguide_api.py      # Main FastAPI backend
├── glycoguide_ai_system.py        # Core AI system
├── glycoguide_server.py           # Server utilities
├── run.py                          # Run script
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

## 🔗 API Endpoints

### Health & Status
- `GET /api/health` - System health check

### Meal Analysis
- `POST /api/analyze-meal` - Analyze meal image
  - Body: `{ "image": "base64_string", "user_id": "string" }`
  - Returns: Complete nutrition analysis with vision data

### Demo
- `POST /api/analyze-meal-demo` - Demo analysis (no Vision API needed)

### A1C Tracking
- `GET /api/a1c/current` - Get current A1C level
- `GET /api/a1c/history` - Get A1C history
- `POST /api/a1c/update` - Update A1C measurement

### Goals
- `GET /api/goals` - Get user goals
- `POST /api/goals` - Create new goal
- `PUT /api/goals/:id` - Update goal

### Progress
- `GET /api/progress` - Get progress tracking
- `POST /api/progress` - Log progress update

## 🧠 AI Agent Architecture

### Vision Agent
- Detects foods in meal images using Google Cloud Vision
- Maps Google labels to internal food database (100+ items)
- Returns confidence scores and food categories

### Nutrition Agent
- Calculates macronutrient composition
- Computes glycemic index and glycemic load
- Analyzes fiber, sugar, and carbohydrate content
- Provides nutritional scored ratings

### Recommendation Agent
- Generates personalized meal suggestions
- Offers cooking alternatives
- Provides portion control advice
- Suggests compatible side dishes

### A1C Analysis Agent
- Tracks blood glucose trends
- Extracts A1C levels from images/documents
- Predicts glucose patterns
- Suggests dietary adjustments

### Goal Planning Agent
- Creates realistic health objectives
- Prioritizes goals by impact
- Tracks goal progress
- Adjusts targets based on data

### Progress Tracking Agent
- Monitors achievement rates
- Generates progress reports
- Identifies patterns and trends
- Celebrates milestones

### Orchestrator Agent
- Coordinates all agents
- Routes requests intelligently
- Manages LLM fallbacks
- Aggregates results

## 🔐 Food Database

The system includes **100+ food items** with:
- Glycemic Index (GI) values (0-100 scale)
- Fiber content (grams)
- Cuisine categories (Italian, Asian, Mexican, etc.)
- Portion sizes
- Nutritional data

### Recent Additions
- 🍦 Ice cream varieties (vanilla, chocolate)
- 🍰 Desserts (cake, brownie, cookie, donut)
- 🍪 Sweets (candy, chocolate, pie)
- 🥮 International desserts (gelato, tiramisu, mango sticky rice)
- 🍮 Frozen treats (yogurt, ice pop, popsicle)

## 🛠️ Technology Stack

**Backend**
- FastAPI (async web framework)
- Uvicorn (ASGI server)
- SQLite (embedded database)
- Python 3.11+

**AI/ML**
- Google Cloud Vision API
- OpenAI GPT-4
- Anthropic Claude
- Google Gemini

**Frontend**
- HTML5
- Vanilla JavaScript
- Base64 image encoding
- RESTful API integration

**DevOps**
- Git version control
- Environment-based configuration
- Modular agent architecture

## 📊 Data Flow

```
User Upload (Image)
    ↓
Frontend (Base64 Encoding)
    ↓
FastAPI Backend
    ↓
Orchestrator Agent
    ├→ Vision Agent (Google Cloud Vision)
    │  └→ Food Detection & Mapping
    ├→ Nutrition Agent
    │  └→ GI/GL Calculation
    └→ Recommendation Agent
       └→ Personalized Suggestions
    ↓
Database Storage
    ↓
Frontend Display
    └→ Results & Recommendations
```

## ⚙️ Configuration

### Environment Variables

Create `.env.local` with:

```env
# LLM APIs
OPENAI_API_KEY=sk-your-key-here
ANTHROPIC_API_KEY=sk-ant-your-key-here
GOOGLE_API_KEY=your-google-api-key

# Google Vision
GOOGLE_VISION_CREDENTIALS=./credentials/credentials.json

# Backend
API_HOST=0.0.0.0
API_PORT=8001
DEBUG=False

# Database
DATABASE_URL=sqlite:///data/glycoguide.db
```

## 🧪 Testing

### Health Check
```bash
curl http://localhost:8001/api/health
```

### Demo Analysis
```bash
curl -X POST http://localhost:8001/api/analyze-meal-demo \
  -H "Content-Type: application/json" \
  -d '{"scenario": "healthy_lunch"}'
```

## 📚 Documentation

Additional documentation available:
- [QUICK_START.md](QUICK_START.md) - Quick start guide
- [SYSTEM_STATUS.md](SYSTEM_STATUS.md) - Current system status
- [GOOGLE_VISION_SETUP.md](GOOGLE_VISION_SETUP.md) - Vision API setup
- [BUILD_GUIDE.md](BUILD_GUIDE.md) - Comprehensive build instructions

## 🐛 Troubleshooting

### Backend Won't Start
- Check Python 3.11+ is installed: `python --version`
- Verify port 8001 is available: `netstat -an | findstr 8001`
- Check API keys in `.env.local`

### Vision API Errors
- Verify `credentials.json` exists in `credentials/`
- Check Google Cloud project has Vision API enabled
- Ensure credential file has read permissions

### "Foods Not Detected"
- Verify Vision API is properly configured
- Check image quality and lighting
- Ensure food is clearly visible in image

### Port Already in Use
```bash
# Windows - Kill process on port 8001
netstat -ano | findstr :8001
taskkill /PID <PID> /F
```

## 📈 Performance

- Image processing: < 2 seconds
- Nutrition analysis: < 5 seconds
- Full meal analysis: < 10 seconds
- API response time: < 500ms (cached)

## 🤝 Contributing

Contributions welcome! Areas for enhancement:
- Additional food database items
- More LLM integrations
- Mobile app development
- Enhanced Vision API accuracy
- Meal planning features

## 📝 License

MIT License - See LICENSE file for details

## 👥 Support

For issues, questions, or suggestions:
- Open an GitHub issue
- Check existing documentation
- Review troubleshooting section

## 🎯 Roadmap

**v2.1 (Planned)**
- Mobile app (React Native)
- Meal planning engine
- Grocery list generation
- Restaurant menu integration

**v3.0 (Future)**
- Wearable integration (continuous glucose monitoring)
- Social features (meal sharing)
- Doctor dashboard
- Insurance integration

---

**GlycoGuide™** - Empowering better health through AI-powered nutrition insights.

Built with ❤️ for improved diabetes management and overall wellness.

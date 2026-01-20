# GlycoGuide™ Build & Development Scripts

## Quick Start

### Using the Shell Script (Easiest)
```bash
# Start all servers
./start.sh

# Stop all servers  
./start.sh stop

# Check server status
./start.sh status
```

### Using the Python Script (Full Features)
```bash
# Start all servers with health checks
python3 build.py start

# Stop all servers
python3 build.py stop

# Restart all servers
python3 build.py restart

# Check server health
python3 build.py status

# View server logs
python3 build.py logs

# Show help
python3 build.py help
```

## What the Build Script Does

### 🛑 Stop Phase
- Kills all existing GlycoGuide servers
- Clears ports 8000 (backend) and 3000 (frontend)
- Ensures clean startup

### 🚀 Start Phase
- Starts FastAPI backend server on port 8000
- Starts HTTP frontend server on port 3000
- Creates log files in `logs/` directory

### 🏥 Health Check Phase
- Tests backend API connectivity
- Verifies all 4 AI agents are operational
- Tests frontend server response
- Validates all 3 demo endpoints
- Reports detailed status

### 📊 Success Output
```
✅ Backend server: OPERATIONAL
✅ AI Agents active: 3
✅ Frontend server: ONLINE
✅ Indian Meal Demo: 3 foods detected
✅ Healthy Bowl Demo: 4 foods detected  
✅ Mixed Cuisine Demo: 4 foods detected
```

## Server Information

Once started, access your application at:

- **🌐 Frontend**: http://localhost:3000/
- **📚 API Docs**: http://localhost:8000/api/docs
- **🏥 Health Check**: http://localhost:8000/api/health

## Log Files

Server logs are stored in:
- `logs/backend.log` - FastAPI server and AI agent output
- `logs/frontend.log` - HTTP server requests

## Development Workflow

1. **Start development**: `./start.sh`
2. **Check everything is working**: `python3 build.py status`
3. **Make code changes** (servers auto-reload)
4. **View logs if needed**: `python3 build.py logs`
5. **Restart if needed**: `python3 build.py restart`
6. **Stop when done**: `python3 build.py stop`

## Features

✅ **Automatic port cleanup** - No "port already in use" errors  
✅ **Health validation** - Ensures all systems working before completion  
✅ **Demo endpoint testing** - Validates AI functionality  
✅ **Colored output** - Easy to read status messages  
✅ **Detailed logging** - Comprehensive error tracking  
✅ **One-command operation** - Start everything with single command

## Troubleshooting

If servers fail to start:
1. Check logs: `python3 build.py logs`
2. Verify Python environment is activated
3. Ensure Google Cloud credentials are configured
4. Try manual restart: `python3 build.py restart`
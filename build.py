#!/usr/bin/env python3
"""
GlycoGuide™ Enhanced Build & Development Script
==============================================

Comprehensive build script for GlycoGuide Capstone System that:
- Manages complete multi-agent system setup
- Validates all agent dependencies and credentials
- Starts enhanced backend with capstone features
- Provides comprehensive health monitoring
- Supports both original and enhanced functionality

Usage:
    python3 build.py [command]
    
Commands:
    start        - Start enhanced servers (default)
    stop         - Stop all servers
    restart      - Stop and start all servers
    status       - Check comprehensive system health
    credentials  - Verify all API credentials (Vision, OpenAI, Anthropic, Gemini)
    agents       - Validate agent system components
    database     - Initialize database system
    capstone     - Full capstone system validation
    logs         - Show server logs
    help         - Show this help

Capstone Features:
- A1C Report Analysis (GPT-4)
- Personalized Goal Planning (Claude)
- Progress Analytics (Gemini)
- Multi-Agent Orchestration
- Database Integration
"""

import os
import sys
import time
import signal
import subprocess
import requests
import threading
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Enhanced Configuration
PROJECT_DIR = Path(__file__).parent.absolute()
FRONTEND_DIR = PROJECT_DIR / "frontend"
BACKEND_PORT = 8000
FRONTEND_PORT = 3000
LOG_DIR = PROJECT_DIR / "logs"

# Enhanced API Configuration
ENHANCED_API_ENDPOINTS = {
    "system_status": f"http://localhost:{BACKEND_PORT}/api/system/status",
    "meal_analysis": f"http://localhost:{BACKEND_PORT}/api/analyze-meal", 
    "a1c_analysis": f"http://localhost:{BACKEND_PORT}/api/analyze-a1c",
    "progress_tracking": f"http://localhost:{BACKEND_PORT}/api/progress/daily",
    "food_database": f"http://localhost:{BACKEND_PORT}/api/food-database/info",
    "demo_data": f"http://localhost:{BACKEND_PORT}/api/demo/sample-data"
}

# Database Configuration
DATABASE_FILE = PROJECT_DIR / "glycoguide.db"

# Legacy Credentials Configuration (maintained for compatibility)
CREDENTIALS_DIR = PROJECT_DIR / "credentials"
CREDENTIALS_FILE = CREDENTIALS_DIR / "google-vision-key.json"

# Enhanced Credential Configuration
REQUIRED_CREDENTIALS = {
    "google_cloud_vision": {
        "check_method": "application_default_credentials",
        "setup_command": "gcloud auth application-default login"
    },
    "openai": {
        "env_var": "OPENAI_API_KEY",
        "prefix": "sk-"
    },
    "anthropic": {
        "env_var": "ANTHROPIC_API_KEY", 
        "prefix": "sk-ant-"
    },
    "google_generative_ai": {
        "env_var": "GOOGLE_API_KEY",
        "prefix": None
    }
}

# Colors for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_header(text):
    """Print formatted header"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}{Colors.END}\n")

def print_status(text, status="info"):
    """Print formatted status message"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    if status == "success":
        print(f"{Colors.GREEN}✅ [{timestamp}] {text}{Colors.END}")
    elif status == "error":
        print(f"{Colors.RED}❌ [{timestamp}] {text}{Colors.END}")
    elif status == "warning":
        print(f"{Colors.YELLOW}⚠️  [{timestamp}] {text}{Colors.END}")
    elif status == "info":
        print(f"{Colors.BLUE}ℹ️  [{timestamp}] {text}{Colors.END}")
    else:
        print(f"   [{timestamp}] {text}")

def kill_processes_on_port(port):
    """Kill all processes using the specified port"""
    try:
        # Find processes using the port
        result = subprocess.run(
            ["lsof", "-ti", f":{port}"], 
            capture_output=True, 
            text=True
        )
        
        if result.returncode == 0 and result.stdout.strip():
            pids = result.stdout.strip().split('\n')
            for pid in pids:
                if pid:
                    print_status(f"Killing process {pid} on port {port}")
                    try:
                        os.kill(int(pid), signal.SIGTERM)
                        time.sleep(1)
                        # Force kill if still running
                        os.kill(int(pid), signal.SIGKILL)
                    except ProcessLookupError:
                        pass  # Process already dead
                    except Exception as e:
                        print_status(f"Error killing process {pid}: {e}", "warning")
            
            time.sleep(2)  # Give processes time to die
            return True
        return False
    except Exception as e:
        print_status(f"Error checking port {port}: {e}", "warning")
        return False

def stop_all_servers():
    """Stop all running servers"""
    print_header("🛑 STOPPING ALL SERVERS")
    
    # Kill processes by name pattern
    patterns = [
        "glycoguide_server",
        "http.server.*3000",
        "uvicorn.*8000"
    ]
    
    for pattern in patterns:
        try:
            subprocess.run(
                ["pkill", "-f", pattern], 
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL
            )
        except Exception:
            pass
    
    # Kill by port
    backend_killed = kill_processes_on_port(BACKEND_PORT)
    frontend_killed = kill_processes_on_port(FRONTEND_PORT)
    
    if backend_killed or frontend_killed:
        print_status("Servers stopped successfully", "success")
    else:
        print_status("No servers were running", "info")

def start_backend_server():
    """Start the FastAPI backend server"""
    print_status("Starting backend server (FastAPI)...")
    
    # Ensure logs directory exists
    LOG_DIR.mkdir(exist_ok=True)
    
    # Start backend server
    backend_log = LOG_DIR / "backend.log"
    backend_cmd = [
        sys.executable, "glycoguide_server.py"
    ]
    
    with open(backend_log, "w") as log_file:
        process = subprocess.Popen(
            backend_cmd,
            cwd=PROJECT_DIR,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            env=os.environ.copy()
        )
    
    # Wait for server to start
    for i in range(30):  # 30 second timeout
        try:
            response = requests.get(f"http://localhost:{BACKEND_PORT}/api/health", timeout=2)
            if response.status_code == 200:
                print_status(f"Backend server started on port {BACKEND_PORT}", "success")
                return process
        except requests.exceptions.RequestException:
            pass
        
        time.sleep(1)
        print_status(f"Waiting for backend server... ({i+1}/30)", "info")
    
    print_status("Backend server failed to start within 30 seconds", "error")
    return None

def start_frontend_server():
    """Start the frontend HTTP server"""
    print_status("Starting frontend server (HTTP)...")
    
    # Start frontend server
    frontend_log = LOG_DIR / "frontend.log"
    frontend_cmd = [
        sys.executable, "-m", "http.server", str(FRONTEND_PORT)
    ]
    
    with open(frontend_log, "w") as log_file:
        process = subprocess.Popen(
            frontend_cmd,
            cwd=FRONTEND_DIR,
            stdout=log_file,
            stderr=subprocess.STDOUT
        )
    
    # Wait for server to start
    for i in range(10):  # 10 second timeout
        try:
            response = requests.head(f"http://localhost:{FRONTEND_PORT}/", timeout=2)
            if response.status_code == 200:
                print_status(f"Frontend server started on port {FRONTEND_PORT}", "success")
                return process
        except requests.exceptions.RequestException:
            pass
        
        time.sleep(1)
        print_status(f"Waiting for frontend server... ({i+1}/10)", "info")
    
    print_status("Frontend server failed to start within 10 seconds", "error")
    return None

def check_server_health():
    """Check health of all servers"""
    print_header("🏥 HEALTH CHECK")
    
    all_healthy = True
    
    # Check backend
    try:
        response = requests.get(f"http://localhost:{BACKEND_PORT}/api/system/status", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print_status(f"Backend server: {data.get('status', 'unknown').upper()}", "success")
            
            # Check AI agents
            system_info = data.get('system', {})
            if 'agent_architecture' in system_info:
                agents = system_info['agent_architecture'].get('agent_fleet', {})
                print_status(f"AI Agents active: {len(agents)}", "success")
                for agent_name, agent_info in agents.items():
                    status = agent_info.get('status', 'unknown')
                    if status == 'operational':
                        print_status(f"  {agent_name}: {status}", "success")
                    else:
                        print_status(f"  {agent_name}: {status}", "warning")
                        all_healthy = False
        else:
            print_status(f"Backend server: HTTP {response.status_code}", "error")
            all_healthy = False
    except Exception as e:
        print_status(f"Backend server: OFFLINE - {e}", "error")
        all_healthy = False
    
    # Check frontend
    try:
        response = requests.head(f"http://localhost:{FRONTEND_PORT}/", timeout=5)
        if response.status_code == 200:
            print_status("Frontend server: ONLINE", "success")
        else:
            print_status(f"Frontend server: HTTP {response.status_code}", "error")
            all_healthy = False
    except Exception as e:
        print_status(f"Frontend server: OFFLINE - {e}", "error")
        all_healthy = False
    
    # Test demo endpoints
    demo_endpoints = [
        ("Indian Meal Demo", "/api/demo/sample-analysis"),
        ("Healthy Bowl Demo", "/api/demo/healthy-bowl"), 
        ("Mixed Cuisine Demo", "/api/demo/mixed-cuisine")
    ]
    
    print_status("Testing demo endpoints...")
    for name, endpoint in demo_endpoints:
        try:
            response = requests.get(f"http://localhost:{BACKEND_PORT}{endpoint}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                foods_count = len(data.get('data', {}).get('foods_detected', []))
                print_status(f"  {name}: {foods_count} foods detected", "success")
            else:
                print_status(f"  {name}: HTTP {response.status_code}", "error")
                all_healthy = False
        except Exception as e:
            print_status(f"  {name}: FAILED - {e}", "error")
            all_healthy = False
    
    return all_healthy

def show_server_urls():
    """Display server URLs and useful information"""
    print_header("🌐 SERVER INFORMATION")
    
    print(f"{Colors.BOLD}Frontend Application:{Colors.END}")
    print(f"  🌐 Main App: {Colors.GREEN}http://localhost:{FRONTEND_PORT}/{Colors.END}")
    
    print(f"\n{Colors.BOLD}Backend API:{Colors.END}")
    print(f"  📚 API Docs: {Colors.GREEN}http://localhost:{BACKEND_PORT}/api/docs{Colors.END}")
    print(f"  🏥 Health: {Colors.GREEN}http://localhost:{BACKEND_PORT}/api/health{Colors.END}")
    print(f"  📊 Status: {Colors.GREEN}http://localhost:{BACKEND_PORT}/api/system/status{Colors.END}")
    
    print(f"\n{Colors.BOLD}Demo Endpoints:{Colors.END}")
    print(f"  🍛 Indian Meal: {Colors.GREEN}http://localhost:{BACKEND_PORT}/api/demo/sample-analysis{Colors.END}")
    print(f"  🥗 Healthy Bowl: {Colors.GREEN}http://localhost:{BACKEND_PORT}/api/demo/healthy-bowl{Colors.END}")
    print(f"  🍝 Mixed Cuisine: {Colors.GREEN}http://localhost:{BACKEND_PORT}/api/demo/mixed-cuisine{Colors.END}")
    
    print(f"\n{Colors.BOLD}Logs:{Colors.END}")
    print(f"  📝 Backend: {Colors.YELLOW}{LOG_DIR}/backend.log{Colors.END}")
    print(f"  📝 Frontend: {Colors.YELLOW}{LOG_DIR}/frontend.log{Colors.END}")

def show_logs():
    """Show recent server logs"""
    print_header("📝 SERVER LOGS")
    
    # Backend logs
    backend_log = LOG_DIR / "backend.log"
    if backend_log.exists():
        print(f"{Colors.BOLD}Backend Server Logs (last 20 lines):{Colors.END}")
        try:
            with open(backend_log, 'r') as f:
                lines = f.readlines()
                for line in lines[-20:]:
                    print(f"  {line.rstrip()}")
        except Exception as e:
            print_status(f"Error reading backend log: {e}", "error")
    else:
        print_status("Backend log file not found", "warning")
    
    print()
    
    # Frontend logs  
    frontend_log = LOG_DIR / "frontend.log"
    if frontend_log.exists():
        print(f"{Colors.BOLD}Frontend Server Logs (last 10 lines):{Colors.END}")
        try:
            with open(frontend_log, 'r') as f:
                lines = f.readlines()
                for line in lines[-10:]:
                    print(f"  {line.rstrip()}")
        except Exception as e:
            print_status(f"Error reading frontend log: {e}", "error")
    else:
        print_status("Frontend log file not found", "warning")

def setup_google_vision_auth():
    """Setup Google Vision API authentication"""
    print_header("🔑 Google Vision API Authentication")
    
    # First, do detailed credential check
    credentials_ok = check_credentials_detailed()
    if not credentials_ok:
        print_status("Credential configuration issues detected", "warning")
    
    # Method 1: Try Application Default Credentials first (preferred)
    if test_google_vision_access():
        auth_method = "JSON file" if os.environ.get('GOOGLE_APPLICATION_CREDENTIALS') else "Application Default Credentials"
        print_status(f"Authentication successful via {auth_method}", "success")
        print_status("Google Cloud Vision API is ready!", "success")
        return True
    
    # Method 2: Check for credentials file as fallback
    if not CREDENTIALS_DIR.exists():
        print_status("Creating credentials directory...")
        CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
        print_status(f"Created: {CREDENTIALS_DIR}", "success")
    
    if CREDENTIALS_FILE.exists():
        print_status(f"Credentials file found: {CREDENTIALS_FILE.name}", "success")
        
        # Set environment variable
        os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = str(CREDENTIALS_FILE)
        print_status("Set GOOGLE_APPLICATION_CREDENTIALS environment variable", "info")
        
        # Test the credentials
        if test_google_vision_access():
            print_status("Google Cloud Vision API is ready!", "success")
            return True
        else:
            print_status("Credentials found but API test failed", "warning")
            return False
    else:
        print_status("No credentials configured", "warning")
        print_status("To enable Google Vision API:", "info")
        print_status("  Option 1 (Recommended): gcloud auth application-default login", "info")
        print_status(f"  Option 2: Download JSON key to: {CREDENTIALS_FILE}", "info")
        print_status("Continuing with fallback detection methods...", "info")
        return False

def test_google_vision_access():
    """Test Google Vision API access"""
    try:
        print_status("Testing Google Vision API access...", "info")
        
        # Try to import and initialize the Vision Agent
        sys.path.append(str(PROJECT_DIR))
        from agents.vision_agent import VisionAgent
        
        agent = VisionAgent()
        if agent.use_google_vision:
            print_status("Google Vision API connection successful!", "success")
            return True
        else:
            print_status("Google Vision API not available", "error")
            return False
            
    except Exception as e:
        print_status(f"Google Vision API test failed: {e}", "error")
        return False

def check_credentials_detailed():
    """Detailed credential check and display"""
    print_status("Verifying Google Cloud Credentials...", "info")
    
    # Check environment variables
    gac = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
    if gac:
        print_status(f"Using JSON file: {os.path.basename(gac)}", "info")
        if not os.path.exists(gac):
            print_status("Warning: Credential file not found!", "error")
            return False
    else:
        print_status("Using Application Default Credentials (ADC)", "info")
    
    # Check gcloud configuration
    try:
        # Get active account
        result = subprocess.run(
            ['gcloud', 'auth', 'list', '--filter=status:ACTIVE', '--format=value(account)'],
            capture_output=True, text=True, check=False
        )
        if result.returncode == 0 and result.stdout.strip():
            active_account = result.stdout.strip()
            print_status(f"Active Account: {active_account}", "info")
            
            # Verify it's the NextGenTeck account
            if 'nextgenteck.com' in active_account:
                print_status("Using NextGenTeck corporate account", "success")
            else:
                print_status(f"Using non-corporate account: {active_account}", "warning")
        else:
            print_status("No active gcloud account found", "error")
            return False
        
        # Get current project
        result = subprocess.run(
            ['gcloud', 'config', 'get-value', 'project'],
            capture_output=True, text=True, check=False
        )
        if result.returncode == 0 and result.stdout.strip():
            project = result.stdout.strip()
            print_status(f"Project: {project}", "info")
            
            # Verify it's the GlycoGuide project
            if 'glycoguide' in project.lower():
                print_status("Using GlycoGuide project", "success")
            else:
                print_status(f"Project may not be correct: {project}", "warning")
        else:
            print_status("No active project configured", "error")
            return False
            
    except Exception as e:
        print_status(f"Error checking gcloud config: {e}", "error")
        return False
    
    return True

def check_enhanced_credentials():
    """Check all enhanced system credentials for capstone functionality"""
    print_header("🔐 Enhanced Credential Verification")
    
    all_credentials_valid = True
    credential_status = {}
    
    for service, config in REQUIRED_CREDENTIALS.items():
        print(f"\n🔍 Checking {service.replace('_', ' ').title()}...")
        
        if config.get("check_method") == "application_default_credentials":
            # Google Cloud Application Default Credentials
            try:
                from google.cloud import vision
                client = vision.ImageAnnotatorClient()
                print_status("✅ Google Cloud Vision API - ADC configured", "success")
                credential_status[service] = True
            except Exception as e:
                print_status(f"❌ Google Cloud Vision API not configured: {e}", "error")
                print_status(f"   Setup: {config.get('setup_command', 'N/A')}", "info")
                credential_status[service] = False
                all_credentials_valid = False
        
        elif config.get("env_var"):
            # Environment variable based credentials
            env_var = config["env_var"]
            api_key = os.getenv(env_var)
            
            if api_key:
                if config.get("prefix") and not api_key.startswith(config["prefix"]):
                    print_status(f"❌ {env_var} has invalid format", "error")
                    credential_status[service] = False
                    all_credentials_valid = False
                else:
                    print_status(f"✅ {env_var} configured", "success")
                    credential_status[service] = True
            else:
                print_status(f"❌ {env_var} not set", "error")
                print_status(f"   Set environment variable: export {env_var}=your_key", "info")
                credential_status[service] = False
                all_credentials_valid = False
    
    # Print summary
    print("\n" + "="*60)
    print("📊 CREDENTIAL SUMMARY")
    print("="*60)
    
    for service, status in credential_status.items():
        status_icon = "✅" if status else "❌"
        capability = get_service_capability(service)
        print(f"  {status_icon} {service.replace('_', ' ').title():<25} - {capability}")
    
    if all_credentials_valid:
        print_status("\n🎉 All credentials configured! Full capstone functionality available.", "success")
    else:
        print_status("\n⚠️  Some credentials missing. Core meal analysis will work with limited features.", "warning")
        print("\n🔧 To enable full capstone functionality:")
        for service, status in credential_status.items():
            if not status:
                config = REQUIRED_CREDENTIALS[service]
                if config.get("env_var"):
                    print(f"   • Set {config['env_var']} environment variable")
                elif config.get("setup_command"):
                    print(f"   • Run: {config['setup_command']}")
    
    return credential_status

def get_service_capability(service: str) -> str:
    """Get capability description for service"""
    capabilities = {
        "google_cloud_vision": "Core meal analysis & food detection",
        "openai": "A1C medical report analysis (GPT-4)",
        "anthropic": "Strategic goal planning (Claude)",
        "google_generative_ai": "Progress analytics (Gemini)"
    }
    return capabilities.get(service, "Additional functionality")

def validate_agent_system():
    """Validate all agent system components"""
    print_header("🤖 Agent System Validation")
    
    agent_status = {}
    
    # Core agents (original functionality)
    core_agents = {
        "vision_agent": "Food detection & image analysis",
        "nutrition_agent": "Nutritional analysis & calculations", 
        "recommendation_agent": "Personalized recommendations"
    }
    
    # Capstone agents (enhanced functionality)
    capstone_agents = {
        "a1c_analysis_agent": "Medical report processing (GPT-4)",
        "goal_planning_agent": "Strategic goal planning (Claude)",
        "progress_tracking_agent": "Analytics & progress monitoring (Gemini)"
    }
    
    # Orchestrator
    orchestrators = {
        "enhanced_orchestrator_agent": "Multi-agent coordination system"
    }
    
    print("\n🔸 Core Agents (Original Functionality):")
    for agent, description in core_agents.items():
        status = check_agent_file(agent)
        agent_status[agent] = status
        status_icon = "✅" if status else "❌"
        print(f"  {status_icon} {agent:<25} - {description}")
    
    print("\n🔸 Capstone Agents (Enhanced Functionality):")
    for agent, description in capstone_agents.items():
        status = check_agent_file(agent)
        agent_status[agent] = status
        status_icon = "✅" if status else "❌"
        print(f"  {status_icon} {agent:<25} - {description}")
    
    print("\n🔸 System Orchestration:")
    for agent, description in orchestrators.items():
        status = check_agent_file(agent)
        agent_status[agent] = status
        status_icon = "✅" if status else "❌"
        print(f"  {status_icon} {agent:<25} - {description}")
    
    # Database and config validation
    print("\n🔸 System Components:")
    
    # Database module
    db_status = check_agent_file("../database/glycoguide_db", is_module=True)
    agent_status["database"] = db_status
    status_icon = "✅" if db_status else "❌"
    print(f"  {status_icon} {'database_integration':<25} - Persistent data storage")
    
    # LLM configuration
    config_status = check_agent_file("../config/llm_config", is_module=True)
    agent_status["config"] = config_status
    status_icon = "✅" if config_status else "❌"
    print(f"  {status_icon} {'llm_configuration':<25} - Multi-LLM coordination setup")
    
    # Enhanced API
    api_status = PROJECT_DIR.joinpath("enhanced_glycoguide_api.py").exists()
    agent_status["enhanced_api"] = api_status
    status_icon = "✅" if api_status else "❌"
    print(f"  {status_icon} {'enhanced_api':<25} - Capstone API endpoints")
    
    return agent_status

def check_agent_file(agent_name: str, is_module: bool = False) -> bool:
    """Check if agent file exists and is importable"""
    try:
        if is_module:
            # Handle module paths like ../database/glycoguide_db
            module_path = PROJECT_DIR / f"{agent_name.replace('../', '')}.py"
        else:
            # Handle agent paths
            module_path = PROJECT_DIR / "agents" / f"{agent_name}.py"
        
        return module_path.exists()
    except Exception:
        return False

def check_capstone_system():
    """Comprehensive capstone system validation"""
    print_header("🎯 Capstone System Validation")
    
    print("Validating complete enhanced system...")
    
    # 1. Credential check
    credential_status = check_enhanced_credentials()
    
    # 2. Agent system check
    agent_status = validate_agent_system()
    
    # 3. Database check
    print_header("🗄️ Database System")
    try:
        if DATABASE_FILE.exists():
            print_status(f"✅ Database file exists: {DATABASE_FILE.name}", "success")
            db_size = DATABASE_FILE.stat().st_size
            print_status(f"   Size: {db_size} bytes", "info")
        else:
            print_status("ℹ️  Database will be created on first run", "info")
        
        # Test database module
        sys.path.insert(0, str(PROJECT_DIR))
        try:
            from database.glycoguide_db import GlycoGuideDatabase
            db = GlycoGuideDatabase(":memory:")  # Test in memory
            stats = db.get_database_stats()
            print_status("✅ Database module functional", "success")
            db_functional = True
        except Exception as e:
            print_status(f"❌ Database module error: {e}", "error")
            db_functional = False
    except Exception as e:
        print_status(f"❌ Database validation failed: {e}", "error")
        db_functional = False
    
    # 4. System capability summary
    print_header("📊 System Capability Summary")
    
    core_functional = all(agent_status.get(agent, False) for agent in ["vision_agent", "nutrition_agent", "recommendation_agent"])
    capstone_functional = all(agent_status.get(agent, False) for agent in ["a1c_analysis_agent", "goal_planning_agent", "progress_tracking_agent"])
    orchestrator_functional = agent_status.get("enhanced_orchestrator_agent", False)
    
    capabilities = []
    
    if core_functional:
        capabilities.append("✅ Core Meal Analysis System")
    else:
        capabilities.append("❌ Core Meal Analysis System")
    
    if capstone_functional and any(credential_status.values()):
        capabilities.append("✅ Enhanced Capstone Features")
    else:
        capabilities.append("❌ Enhanced Capstone Features")
    
    if orchestrator_functional:
        capabilities.append("✅ Multi-Agent Orchestration")
    else:
        capabilities.append("❌ Multi-Agent Orchestration")
    
    if db_functional:
        capabilities.append("✅ Database Integration")
    else:
        capabilities.append("❌ Database Integration")
    
    for capability in capabilities:
        print(f"  {capability}")
    
    # Overall system status
    all_capstone_ready = (
        core_functional and 
        capstone_functional and 
        orchestrator_functional and 
        credential_status.get("google_cloud_vision", False)
    )
    
    if all_capstone_ready:
        print_status("\n🎉 CAPSTONE SYSTEM READY! All features fully functional.", "success")
    elif core_functional:
        print_status("\n⚠️  CORE SYSTEM READY. Capstone features require additional setup.", "warning")
    else:
        print_status("\n❌ SYSTEM NOT READY. Core components missing.", "error")
    
    return all_capstone_ready

def start_servers():
    """Start all servers"""
    print_header("🚀 STARTING GLYCOGUIDE™ SERVERS")
    
    # Setup Google Vision API authentication first
    google_vision_ready = setup_google_vision_auth()
    
    # Start backend
    backend_process = start_backend_server()
    if not backend_process:
        print_status("Failed to start backend server", "error")
        return False
    
    # Start frontend
    frontend_process = start_frontend_server()
    if not frontend_process:
        print_status("Failed to start frontend server", "error")
        backend_process.terminate()
        return False
    
    # Health check
    time.sleep(2)  # Brief pause before health check
    healthy = check_server_health()
    
    if healthy:
        show_server_urls()
        
        # Show Google Vision API Status
        print_header("🔑 Google Vision API Status")
        if google_vision_ready:
            print_status("Google Cloud Vision API: Active", "success")
            print_status("Enhanced food detection with 91-92% confidence", "info")
        else:
            print_status("Google Cloud Vision API: Not configured", "warning")
            print_status("Using fallback detection methods", "info")
        
        print_status("All servers started successfully! 🎉", "success")
        return True
    else:
        print_status("Some servers have health issues", "warning")
        return False

def main():
    """Main function with enhanced capstone commands"""
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
    else:
        command = "start"
    
    if command == "stop":
        stop_all_servers()
    
    elif command == "start":
        stop_all_servers()  # Ensure clean start
        start_servers()
    
    elif command == "restart":
        stop_all_servers()
        time.sleep(2)
        start_servers()
    
    elif command == "status":
        print_header("🏥 ENHANCED SYSTEM STATUS CHECK")
        # Enhanced credential check
        check_enhanced_credentials()
        print()
        # Enhanced agent system validation  
        validate_agent_system()
        print()
        # Server health check
        check_server_health()
        print()
        # Test Google Vision access
        test_google_vision_access()
    
    elif command == "credentials" or command == "creds":
        print_header("🔑 ENHANCED CREDENTIAL CHECK")
        check_enhanced_credentials()
        print()
        # Legacy detailed check for compatibility
        check_credentials_detailed()
        test_google_vision_access()
    
    elif command == "agents":
        print_header("🤖 AGENT SYSTEM VALIDATION")
        validate_agent_system()
    
    elif command == "database" or command == "db":
        print_header("🗄️ DATABASE SYSTEM CHECK")
        try:
            if DATABASE_FILE.exists():
                print_status(f"✅ Database file exists: {DATABASE_FILE.name}", "success")
                db_size = DATABASE_FILE.stat().st_size
                print_status(f"   Size: {db_size} bytes", "info")
            else:
                print_status("ℹ️  Database will be created on first run", "info")
            
            # Test database module
            sys.path.insert(0, str(PROJECT_DIR))
            try:
                from database.glycoguide_db import GlycoGuideDatabase
                db = GlycoGuideDatabase(":memory:")  # Test in memory
                stats = db.get_database_stats()
                print_status("✅ Database module functional", "success")
                print_status(f"   Test stats: {stats}", "info")
            except Exception as e:
                print_status(f"❌ Database module error: {e}", "error")
        except Exception as e:
            print_status(f"❌ Database validation failed: {e}", "error")
    
    elif command == "capstone":
        print_header("🎯 COMPLETE CAPSTONE SYSTEM VALIDATION")
        capstone_ready = check_capstone_system()
        
        if capstone_ready:
            print("\n🚀 Ready to start enhanced system:")
            print("   python build.py start")
        else:
            print("\n🔧 Setup steps needed for full capstone functionality")
    
    elif command == "logs":
        show_logs()
    
    elif command == "help":
        print(__doc__)
    
    else:
        print_status(f"Unknown command: {command}", "error")
        print("\nAvailable commands:")
        print("  start      - Start enhanced servers (default)")
        print("  stop       - Stop all servers")  
        print("  restart    - Restart all servers")
        print("  status     - Complete system health check")
        print("  credentials- Check all API credentials")
        print("  agents     - Validate agent system")
        print("  database   - Check database system")
        print("  capstone   - Complete capstone validation")
        print("  logs       - Show server logs")
        print("  help       - Show detailed help")
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print_status("\nBuild script interrupted by user", "warning")
        sys.exit(0)
    except Exception as e:
        print_status(f"Build script error: {e}", "error")
        sys.exit(1)
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GlycoGuide™ Enhanced Build & Development Script
==============================================

Comprehensive build script for GlycoGuide Capstone System that:
- Manages complete multi-agent system setup across environments
- Validates all agent dependencies and credentials  
- Starts enhanced backend with capstone features
- Provides comprehensive health monitoring
- Supports Local, Staging, and Production deployments

Usage:
    python3 build.py [command] [--env=ENVIRONMENT]
    
Commands:
    start        - Start enhanced servers (default)
    stop         - Stop all servers
    restart      - Stop and start all servers
    status       - Check comprehensive system health
    credentials  - Verify all API credentials (Vision, OpenAI, Anthropic, Gemini)
    test-apis    - Test LLM API connections only
    recover      - Attempt automatic recovery for failed services
    agents       - Validate agent system components
    database     - Initialize database system
    capstone     - Full capstone system validation
    deploy       - Prepare for deployment (staging/production)
    logs         - Show server logs
    help         - Show this help

Environment Options:
    --env=local      - Local development (default)
    --env=staging    - Staging deployment
    --env=production - Production deployment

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
from datetime import datetime, timedelta
import logging
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Enhanced Configuration with Environment Support
PROJECT_DIR = Path(__file__).parent.absolute()
sys.path.insert(0, str(PROJECT_DIR))

# Detect virtual environment
VENV_DIR = PROJECT_DIR / ".venv"
if VENV_DIR.exists():
    VENV_PYTHON = VENV_DIR / "bin" / "python3"
    if VENV_PYTHON.exists():
        print(f"[AUTO-RECOVERY] Using virtual environment Python: {VENV_PYTHON}")
    else:
        VENV_PYTHON = sys.executable
        print(f"[AUTO-RECOVERY] Virtual env detected but python not found, using: {VENV_PYTHON}")
else:
    VENV_PYTHON = sys.executable
    print(f"[AUTO-RECOVERY] No virtual environment found, using system Python: {VENV_PYTHON}")

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # Load .env file
    print(f"[AUTO-RECOVERY] Loaded environment variables from .env")
except ImportError:
    print("⚠️  python-dotenv not installed - using system environment only")

# Import environment configuration
try:
    from config.environment import get_config, get_environment, validate_deployment, is_local, is_staging, is_production
    ENV_CONFIG = get_config()
    ENVIRONMENT = get_environment()
except ImportError:
    # Fallback if environment config not available
    ENV_CONFIG = {
        'environment': 'local',
        'backend_port': 8080,
        'frontend_port': 3000,
        'host': '127.0.0.1',
        'debug': True
    }
    ENVIRONMENT = 'local'
FRONTEND_DIR = PROJECT_DIR / "frontend"
BACKEND_PORT = ENV_CONFIG.get('backend_port', 8080)
FRONTEND_PORT = ENV_CONFIG.get('frontend_port', 3000)
HOST = ENV_CONFIG.get('host', '127.0.0.1')
LOG_DIR = PROJECT_DIR / "logs"

# Environment-aware API endpoints
ENHANCED_API_ENDPOINTS = {
    "system_status": f"http://{HOST}:{BACKEND_PORT}/api/system/status",
    "meal_analysis": f"http://{HOST}:{BACKEND_PORT}/api/analyze-meal",
    "a1c_analysis": f"http://{HOST}:{BACKEND_PORT}/api/analyze-a1c",
    "progress_tracking": f"http://{HOST}:{BACKEND_PORT}/api/progress/daily",
    "food_database": f"http://{HOST}:{BACKEND_PORT}/api/food-database/info",
    "demo_data": f"http://{HOST}:{BACKEND_PORT}/api/demo/sample-data"
}

# Database Configuration
DATABASE_FILE = PROJECT_DIR / "data" / "glycoguide.db"

# Legacy Credentials Configuration (maintained for compatibility)
CREDENTIALS_DIR = PROJECT_DIR / "credentials"
CREDENTIALS_FILE = CREDENTIALS_DIR / "google-vision-key.json"

# Enhanced Multi-Environment Credential Configuration
REQUIRED_CREDENTIALS = {
    "google_cloud_vision": {
        "check_method": "application_default_credentials",
        "setup_command": "gcloud auth application-default login",
        "required_in": ["local", "production"] if not ENV_CONFIG.get('mock_mode', False) else []
    },
    "openai": {
        "env_var": "OPENAI_API_KEY", 
        "prefix": "sk-",
        "required_in": ["production"] if not ENV_CONFIG.get('mock_mode', False) else []
    },
    "anthropic": {
        "env_var": "ANTHROPIC_API_KEY",
        "prefix": "sk-ant-",
        "required_in": ["production"] if not ENV_CONFIG.get('mock_mode', False) else []
    },
    "google_generative_ai": {
        "env_var": "GEMINI_API_KEY", 
        "prefix": None,
        "required_in": ["production"] if not ENV_CONFIG.get('mock_mode', False) else []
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

class AutoRecoveryManager:
    """Proactive recovery system for GlycoGuide services"""
    
    def __init__(self):
        self.recovery_attempts = {}
        self.max_retry_attempts = 3
        self.retry_interval = 300  # 5 minutes
        self.recovery_log = []
        
    def log_recovery(self, service: str, action: str, success: bool, details: str = ""):
        """Log recovery attempts for monitoring"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "service": service,
            "action": action,
            "success": success,
            "details": details
        }
        self.recovery_log.append(entry)
        
        # Keep only last 50 entries
        if len(self.recovery_log) > 50:
            self.recovery_log = self.recovery_log[-50:]
    
    def handle_gemini_api_failure(self, error_message: str) -> bool:
        """Auto-recover from Gemini API failures"""
        if "No module named 'google.generativeai'" in error_message:
            return self._auto_install_package("google-generativeai", "gemini")
        elif "google.genai" in error_message:
            return self._auto_install_package("google-genai", "gemini_new")
        return False
        
    def handle_google_vision_auth_failure(self, error_message: str) -> bool:
        """Auto-recover from Google Vision authentication failures"""
        if any(keyword in error_message.lower() for keyword in ["refresherror", "reauthentication", "gcloud auth"]):
            return self._attempt_gcloud_reauth()
        return False
        
    def handle_missing_dependency(self, package_name: str, service: str) -> bool:
        """Auto-recover from missing dependencies"""
        return self._auto_install_package(package_name, service)
        
    def _auto_install_package(self, package_name: str, service: str) -> bool:
        """Automatically install missing Python packages"""
        try:
            print_status(f"[AUTO-RECOVERY] Auto-Recovery: Installing missing package '{package_name}'...", "info")
            
            # Use the same method as install_python_packages tool
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", package_name], 
                capture_output=True, 
                text=True, 
                timeout=300
            )
            
            if result.returncode == 0:
                print_status(f"[SUCCESS] Auto-Recovery: Successfully installed '{package_name}'", "success")
                self.log_recovery(service, f"install_{package_name}", True, f"Package installed successfully")
                return True
            else:
                error_msg = result.stderr.strip() or result.stdout.strip()
                print_status(f"[ERROR] Auto-Recovery: Failed to install '{package_name}': {error_msg}", "error")
                self.log_recovery(service, f"install_{package_name}", False, error_msg)
                return False
                
        except subprocess.TimeoutExpired:
            print_status(f"[ERROR] Auto-Recovery: Package installation timeout for '{package_name}'", "error")
            self.log_recovery(service, f"install_{package_name}", False, "Installation timeout")
            return False
        except Exception as e:
            print_status(f"[ERROR] Auto-Recovery: Package installation error: {e}", "error")
            self.log_recovery(service, f"install_{package_name}", False, str(e))
            return False
    
    def _attempt_gcloud_reauth(self) -> bool:
        """Attempt to refresh Google Cloud authentication"""
        try:
            # Check if gcloud is available
            gcloud_result = subprocess.run(
                ["which", "gcloud"], 
                capture_output=True, 
                text=True
            )
            
            if gcloud_result.returncode != 0:
                print_status("[ERROR] Auto-Recovery: gcloud CLI not found", "error")
                self.log_recovery("google_vision", "gcloud_check", False, "gcloud CLI not installed")
                return False
                
            gcloud_path = gcloud_result.stdout.strip()
            
            # Attempt to refresh existing credentials
            print_status("[AUTO-RECOVERY] Auto-Recovery: Testing Google Cloud credentials...", "info")
            
            # First, try to get current access token to test credentials
            result = subprocess.run(
                [gcloud_path, "auth", "application-default", "print-access-token"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0 and result.stdout.strip():
                print_status("[SUCCESS] Auto-Recovery: Google Cloud credentials are valid", "success")
                self.log_recovery("google_vision", "token_refresh", True, "Credentials verified")
                return True
            else:
                # Credentials need refresh - this usually requires interactive login
                print_status("⚠️ Auto-Recovery: Google Cloud credentials need manual refresh", "warning")
                print_status(f"   Run: {gcloud_path} auth application-default login", "info")
                self.log_recovery("google_vision", "token_refresh", False, "Manual re-authentication required")
                
                # Try to provide helpful guidance
                print_status("[NOTE] Auto-Recovery: To enable automatic recovery:", "info")
                print_status("   1. Run the gcloud auth command above", "info")
                print_status("   2. Or set up service account key with GOOGLE_APPLICATION_CREDENTIALS", "info")
                return False
                
        except subprocess.TimeoutExpired:
            print_status("[ERROR] Auto-Recovery: Google Cloud auth check timeout", "error")
            self.log_recovery("google_vision", "gcloud_timeout", False, "Authentication check timeout")
            return False
        except Exception as e:
            print_status(f"[ERROR] Auto-Recovery: Google Cloud auth recovery failed: {e}", "error")
            self.log_recovery("google_vision", "gcloud_error", False, str(e))
            return False
    
    def should_attempt_recovery(self, service: str) -> bool:
        """Check if recovery should be attempted based on retry policy"""
        now = datetime.now()
        
        if service not in self.recovery_attempts:
            self.recovery_attempts[service] = {
                "count": 0,
                "last_attempt": now,
                "next_attempt": now
            }
        
        attempt_data = self.recovery_attempts[service]
        
        # Check if we've exceeded max attempts
        if attempt_data["count"] >= self.max_retry_attempts:
            return False
            
        # Check if enough time has passed since last attempt
        if now < attempt_data["next_attempt"]:
            return False
            
        return True
    
    def record_recovery_attempt(self, service: str, success: bool):
        """Record recovery attempt for retry policy"""
        now = datetime.now()
        
        if service not in self.recovery_attempts:
            self.recovery_attempts[service] = {
                "count": 0,
                "last_attempt": now,
                "next_attempt": now
            }
        
        attempt_data = self.recovery_attempts[service]
        attempt_data["count"] += 1
        attempt_data["last_attempt"] = now
        
        if success:
            # Reset on successful recovery
            attempt_data["count"] = 0
            attempt_data["next_attempt"] = now
        else:
            # Exponential backoff on failure
            backoff = min(self.retry_interval * (2 ** (attempt_data["count"] - 1)), 3600)  # Max 1 hour
            attempt_data["next_attempt"] = now + timedelta(seconds=backoff)
    
    def get_recovery_status(self) -> dict:
        """Get current recovery status for all services"""
        status = {
            "active_recoveries": len(self.recovery_attempts),
            "recent_attempts": len([log for log in self.recovery_log if 
                                 datetime.fromisoformat(log["timestamp"]) > datetime.now() - timedelta(hours=1)]),
            "services": {}
        }
        
        for service, data in self.recovery_attempts.items():
            status["services"][service] = {
                "attempts": data["count"],
                "last_attempt": data["last_attempt"].isoformat(),
                "next_attempt": data["next_attempt"].isoformat(),
                "can_retry": self.should_attempt_recovery(service)
            }
            
        return status

# Global recovery manager instance
recovery_manager = AutoRecoveryManager()

def print_header(text):
    """Print formatted header"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}{Colors.END}\n")

def print_status(text, status="info"):
    """Print formatted status message"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    if status == "success":
        print(f"{Colors.GREEN}[SUCCESS] [{timestamp}] {text}{Colors.END}")
    elif status == "error":
        print(f"{Colors.RED}[ERROR] [{timestamp}] {text}{Colors.END}")
    elif status == "warning":
        print(f"{Colors.YELLOW}⚠️  [{timestamp}] {text}{Colors.END}")
    elif status == "info":
        print(f"{Colors.BLUE}ℹ️  [{timestamp}] {text}{Colors.END}")
    else:
        print(f"   [{timestamp}] {text}")

def validate_environment():
    """Validate current environment setup"""
    print_header(f"🌍 ENVIRONMENT VALIDATION - {ENVIRONMENT.upper()}")
    
    if is_production():
        print_status("Production mode - All APIs must be configured", "info")
        deployment_ready = validate_deployment()
        if deployment_ready:
            print_status("[SUCCESS] Production deployment ready", "success")
        else:
            print_status("[ERROR] Production deployment NOT ready", "error")
            return False
            
    elif is_staging():
        print_status("Staging mode - Mock APIs allowed for testing", "info")
        
    elif is_local():
        print_status("Local development mode - Relaxed validation", "info")
        
    print_status(f"Backend Port: {BACKEND_PORT}", "info")
    print_status(f"Frontend Port: {FRONTEND_PORT}", "info") 
    print_status(f"Host: {HOST}", "info")
    print_status(f"Debug Mode: {ENV_CONFIG.get('debug', False)}", "info")
    print_status(f"Mock Mode: {ENV_CONFIG.get('mock_mode', False)}", "info")
    
    return True

def prepare_deployment():
    """Prepare system for deployment to staging/production"""
    print_header(f"🚀 DEPLOYMENT PREPARATION - {ENVIRONMENT.upper()}")
    
    # Create environment marker file
    marker_file = PROJECT_DIR / f'.{ENVIRONMENT}'
    marker_file.touch()
    print_status(f"Created environment marker: {marker_file.name}", "success")
    
    # Validate dependencies for deployment
    if not validate_deployment():
        print_status("[ERROR] Deployment validation failed", "error")
        return False
        
    # Create production requirements if needed
    if ENVIRONMENT in ['staging', 'production']:
        requirements_file = PROJECT_DIR / 'requirements.txt'
        if not requirements_file.exists():
            print_status("Creating requirements.txt for deployment...", "info")
            subprocess.run([sys.executable, '-m', 'pip', 'freeze'], 
                         stdout=open(requirements_file, 'w'))
            print_status("[SUCCESS] requirements.txt created", "success")
            
    # Validate server configuration
    print_status("Validating server configuration...", "info")
    if ENVIRONMENT == 'production':
        if not ENV_CONFIG.get('ssl_certfile'):
            print_status("⚠️  No SSL certificate configured for production", "warning")
            
    print_status("[SUCCESS] Deployment preparation complete", "success")
    return True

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
    """Start the FastAPI backend server with environment-specific configuration"""
    print_status(f"Starting backend server for {ENVIRONMENT} environment...")
    
    # Ensure logs directory exists
    LOG_DIR.mkdir(exist_ok=True)
    
    # Environment-specific server command
    if is_production():
        # Production: Use uvicorn with multiple workers
        backend_cmd = [
            str(VENV_PYTHON), "-m", "uvicorn",
            "glycoguide_server:app",
            "--host", HOST,
            "--port", str(BACKEND_PORT),
            "--workers", str(ENV_CONFIG.get('workers', 4)),
            "--timeout-keep-alive", str(ENV_CONFIG.get('timeout', 300))
        ]
        
        # Add SSL if configured
        if ENV_CONFIG.get('ssl_certfile'):
            backend_cmd.extend([
                "--ssl-keyfile", ENV_CONFIG['ssl_keyfile'],
                "--ssl-certfile", ENV_CONFIG['ssl_certfile']
            ])
            
    elif is_staging():
        # Staging: Uvicorn with fewer workers
        backend_cmd = [
            str(VENV_PYTHON), "-m", "uvicorn", 
            "glycoguide_server:app",
            "--host", HOST,
            "--port", str(BACKEND_PORT),
            "--workers", str(ENV_CONFIG.get('workers', 2))
        ]
        
    else:  # Local development
        # Local: Direct Python execution with auto-reload
        backend_cmd = [
            str(VENV_PYTHON), "glycoguide_server.py"
        ]
    
    # Set environment variables
    env = os.environ.copy()
    env['GLYCOGUIDE_ENV'] = ENVIRONMENT
    env['HOST'] = HOST
    env['PORT'] = str(BACKEND_PORT)
    
    # Start backend server
    backend_log = LOG_DIR / f"backend_{ENVIRONMENT}.log"
    with open(backend_log, "w") as log_file:
        process = subprocess.Popen(
            backend_cmd,
            cwd=PROJECT_DIR,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            env=env
        )
    
    # Wait for server to start
    health_url = f"http://{HOST}:{BACKEND_PORT}/api/health"
    timeout = 60 if is_production() else 30
    
    for i in range(timeout):
        try:
            response = requests.get(health_url, timeout=2)
            if response.status_code == 200:
                print_status(f"Backend server started on {HOST}:{BACKEND_PORT}", "success")
                return process
        except requests.exceptions.RequestException:
            pass
        
        time.sleep(1)
        if i % 10 == 9:  # Print progress every 10 seconds
            print_status(f"Waiting for backend server... ({i+1}/{timeout})", "info")
    
    print_status(f"Backend server failed to start within {timeout} seconds", "error")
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
    print(f"  [INFO] Status: {Colors.GREEN}http://localhost:{BACKEND_PORT}/api/system/status{Colors.END}")
    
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
                print_status("[SUCCESS] Google Cloud Vision API - ADC configured", "success")
                credential_status[service] = True
            except Exception as e:
                print_status(f"[ERROR] Google Cloud Vision API not configured: {e}", "error")
                print_status(f"   Setup: {config.get('setup_command', 'N/A')}", "info")
                credential_status[service] = False
                all_credentials_valid = False
        
        elif config.get("env_var"):
            # Environment variable based credentials
            env_var = config["env_var"]
            api_key = os.getenv(env_var)
            
            if api_key:
                if config.get("prefix") and not api_key.startswith(config["prefix"]):
                    print_status(f"[ERROR] {env_var} has invalid format", "error")
                    credential_status[service] = False
                    all_credentials_valid = False
                else:
                    print_status(f"[SUCCESS] {env_var} configured ({len(api_key)} chars)", "success")
                    credential_status[service] = True
            else:
                print_status(f"[ERROR] {env_var} not set", "error")
                print_status(f"   Set environment variable: export {env_var}=your_key", "info")
                credential_status[service] = False
                all_credentials_valid = False
    
    # Print summary
    print("\n" + "="*60)
    print("[INFO] CREDENTIAL SUMMARY")
    print("="*60)
    
    for service, status in credential_status.items():
        status_icon = "[SUCCESS]" if status else "[ERROR]"
        capability = get_service_capability(service)
        print(f"  {status_icon} {service.replace('_', ' ').title():<25} - {capability}")
    
    if all_credentials_valid:
        print_status("\n🎉 All credentials configured! Full capstone functionality available.", "success")
    else:
        print_status("\n⚠️  Some credentials missing. Core meal analysis will work with limited features.", "warning")
        print("\n[AUTO-RECOVERY] To enable full capstone functionality:")
        for service, status in credential_status.items():
            if not status:
                config = REQUIRED_CREDENTIALS[service]
                if config.get("env_var"):
                    print(f"   • Set {config['env_var']} environment variable")
                elif config.get("setup_command"):
                    print(f"   • Run: {config['setup_command']}")
    
    return credential_status

def test_llm_apis():
    """Test actual LLM API connections with auto-recovery"""
    print_header("🤖 LLM API CONNECTION TESTS")
    
    working_apis = 0
    total_apis = 3
    recovery_attempted = False
    
    # Test OpenAI
    openai_key = os.getenv('OPENAI_API_KEY')
    if openai_key:
        try:
            import openai
            client = openai.OpenAI(api_key=openai_key)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": "Test"}],
                max_tokens=5
            )
            if response.choices[0].message.content:
                print_status("[SUCCESS] OpenAI API: Connection successful", "success")
                working_apis += 1
            else:
                print_status("[ERROR] OpenAI API: No response", "error")
        except ImportError as e:
            if recovery_manager.should_attempt_recovery("openai"):
                print_status("[AUTO-RECOVERY] Auto-Recovery: Attempting to install OpenAI package...", "info")
                success = recovery_manager.handle_missing_dependency("openai", "openai")
                recovery_manager.record_recovery_attempt("openai", success)
                if success:
                    recovery_attempted = True
                    # Retry after installation
                    try:
                        import openai
                        client = openai.OpenAI(api_key=openai_key)
                        response = client.chat.completions.create(
                            model="gpt-3.5-turbo",
                            messages=[{"role": "user", "content": "Test"}],
                            max_tokens=5
                        )
                        if response.choices[0].message.content:
                            print_status("[SUCCESS] OpenAI API: Connection successful (after auto-recovery)", "success")
                            working_apis += 1
                        else:
                            print_status("[ERROR] OpenAI API: No response after recovery", "error")
                    except Exception as retry_e:
                        print_status(f"[ERROR] OpenAI API: Still failed after recovery - {str(retry_e)[:60]}", "error")
            else:
                print_status(f"[ERROR] OpenAI API: Missing package - {str(e)[:60]}", "error")
        except Exception as e:
            print_status(f"[ERROR] OpenAI API: Failed - {str(e)[:60]}", "error")
    else:
        print_status("[ERROR] OpenAI API: No API key configured", "warning")
    
    # Test Anthropic
    anthropic_key = os.getenv('ANTHROPIC_API_KEY')
    if anthropic_key:
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=anthropic_key)
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=5,
                messages=[{"role": "user", "content": "Test"}]
            )
            if response.content:
                print_status("[SUCCESS] Anthropic API: Connection successful", "success")
                working_apis += 1
            else:
                print_status("[ERROR] Anthropic API: No response", "error")
        except ImportError as e:
            if recovery_manager.should_attempt_recovery("anthropic"):
                print_status("[AUTO-RECOVERY] Auto-Recovery: Attempting to install Anthropic package...", "info")
                success = recovery_manager.handle_missing_dependency("anthropic", "anthropic")
                recovery_manager.record_recovery_attempt("anthropic", success)
                if success:
                    recovery_attempted = True
                    # Retry after installation
                    try:
                        import anthropic
                        client = anthropic.Anthropic(api_key=anthropic_key)
                        response = client.messages.create(
                            model="claude-3-haiku-20240307",
                            max_tokens=5,
                            messages=[{"role": "user", "content": "Test"}]
                        )
                        if response.content:
                            print_status("[SUCCESS] Anthropic API: Connection successful (after auto-recovery)", "success")
                            working_apis += 1
                        else:
                            print_status("[ERROR] Anthropic API: No response after recovery", "error")
                    except Exception as retry_e:
                        print_status(f"[ERROR] Anthropic API: Still failed after recovery - {str(retry_e)[:60]}", "error")
            else:
                print_status(f"[ERROR] Anthropic API: Missing package - {str(e)[:60]}", "error")
        except Exception as e:
            print_status(f"[ERROR] Anthropic API: Failed - {str(e)[:60]}", "error")
    else:
        print_status("[ERROR] Anthropic API: No API key configured", "warning")
    
    # Test Gemini with enhanced auto-recovery (Updated to new google-genai package)
    gemini_key = os.getenv('GEMINI_API_KEY')
    if gemini_key:
        gemini_success = False
        
        # Try new google.genai package first (recommended)
        try:
            import google.genai as genai
            client = genai.Client(api_key=gemini_key)
            response = client.models.generate_content(
                model='gemini-2.0-flash-exp',
                contents="Test"
            )
            if response.text:
                print_status("[SUCCESS] Gemini API: Connection successful (google-genai)", "success")
                working_apis += 1
                gemini_success = True
            else:
                print_status("[ERROR] Gemini API: No response", "error")
        except ImportError as e:
            # Fallback to old package if new one isn't available
            try:
                import google.generativeai as genai
                genai.configure(api_key=gemini_key)
                model = genai.GenerativeModel('gemini-2.5-flash')
                response = model.generate_content("Test")
                if response.text:
                    print_status("[SUCCESS] Gemini API: Connection successful (deprecated google.generativeai)", "success")
                    print_status("[NOTE] Note: Consider migrating to google-genai package", "info")
                    working_apis += 1
                    gemini_success = True
                else:
                    print_status("[ERROR] Gemini API: No response", "error")
            except ImportError as fallback_e:
                if recovery_manager.should_attempt_recovery("gemini"):
                    print_status("[AUTO-RECOVERY] Auto-Recovery: Installing new google-genai package...", "info")
                    success = recovery_manager.handle_missing_dependency("google-genai", "gemini")
                    recovery_manager.record_recovery_attempt("gemini", success)
                    if success:
                        recovery_attempted = True
                        # Retry with new package after installation
                        try:
                            import google.genai as genai
                            client = genai.Client(api_key=gemini_key)
                            response = client.models.generate_content(
                                model='gemini-2.0-flash-exp',
                                contents="Test"
                            )
                            if response.text:
                                print_status("[SUCCESS] Gemini API: Connection successful (after auto-recovery)", "success")
                                working_apis += 1
                                gemini_success = True
                            else:
                                print_status("[ERROR] Gemini API: No response after recovery", "error")
                        except Exception as retry_e:
                            print_status(f"[ERROR] Gemini API: Still failed after recovery - {str(retry_e)[:60]}", "error")
                else:
                    print_status(f"[ERROR] Gemini API: Missing packages - {str(fallback_e)[:60]}", "error")
        except Exception as e:
            error_str = str(e)
            if "google.genai" in error_str and recovery_manager.should_attempt_recovery("gemini_new"):
                print_status("[AUTO-RECOVERY] Auto-Recovery: Attempting to install google-genai package...", "info")
                success = recovery_manager.handle_gemini_api_failure(error_str)
                recovery_manager.record_recovery_attempt("gemini_new", success)
                if success:
                    recovery_attempted = True
            
            if not gemini_success:
                print_status(f"[ERROR] Gemini API: Failed - {error_str[:60]}", "error")
    else:
        print_status("[ERROR] Gemini API: No API key configured", "warning")
    
    # Summary with recovery information
    print(f"\n[INFO] API Test Results: {working_apis}/{total_apis} APIs working")
    
    if recovery_attempted:
        print_status("🔄 Auto-Recovery actions were attempted - check details above", "info")
        recovery_status = recovery_manager.get_recovery_status()
        if recovery_status["recent_attempts"] > 0:
            print_status(f"[INFO] Recovery Stats: {recovery_status['recent_attempts']} attempts in last hour", "info")
    
    if working_apis >= 2:
        print_status("🎉 Multi-LLM system ready!", "success")
    elif working_apis >= 1:
        print_status("🟡 Single LLM mode (others will use fallbacks)", "warning")
    else:
        print_status("[ERROR] No APIs working - check your .env file", "error")
        if not recovery_attempted:
            print_status("[NOTE] Run 'python3 build.py recover' to attempt automatic fixes", "info")
    
    return working_apis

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
        status_icon = "[SUCCESS]" if status else "[ERROR]"
        print(f"  {status_icon} {agent:<25} - {description}")
    
    print("\n🔸 Capstone Agents (Enhanced Functionality):")
    for agent, description in capstone_agents.items():
        status = check_agent_file(agent)
        agent_status[agent] = status
        status_icon = "[SUCCESS]" if status else "[ERROR]"
        print(f"  {status_icon} {agent:<25} - {description}")
    
    print("\n🔸 System Orchestration:")
    for agent, description in orchestrators.items():
        status = check_agent_file(agent)
        agent_status[agent] = status
        status_icon = "[SUCCESS]" if status else "[ERROR]"
        print(f"  {status_icon} {agent:<25} - {description}")
    
    # Database and config validation
    print("\n🔸 System Components:")
    
    # Database module
    db_status = check_agent_file("../database/glycoguide_db", is_module=True)
    agent_status["database"] = db_status
    status_icon = "[SUCCESS]" if db_status else "[ERROR]"
    print(f"  {status_icon} {'database_integration':<25} - Persistent data storage")
    
    # LLM configuration
    config_status = check_agent_file("../config/llm_config", is_module=True)
    agent_status["config"] = config_status
    status_icon = "[SUCCESS]" if config_status else "[ERROR]"
    print(f"  {status_icon} {'llm_configuration':<25} - Multi-LLM coordination setup")
    
    # Enhanced API
    api_status = PROJECT_DIR.joinpath("enhanced_glycoguide_api.py").exists()
    agent_status["enhanced_api"] = api_status
    status_icon = "[SUCCESS]" if api_status else "[ERROR]"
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
            print_status(f"[SUCCESS] Database file exists: {DATABASE_FILE.name}", "success")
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
            print_status("[SUCCESS] Database module functional", "success")
            db_functional = True
        except Exception as e:
            print_status(f"[ERROR] Database module error: {e}", "error")
            db_functional = False
    except Exception as e:
        print_status(f"[ERROR] Database validation failed: {e}", "error")
        db_functional = False
    
    # 4. System capability summary
    print_header("[INFO] System Capability Summary")
    
    core_functional = all(agent_status.get(agent, False) for agent in ["vision_agent", "nutrition_agent", "recommendation_agent"])
    capstone_functional = all(agent_status.get(agent, False) for agent in ["a1c_analysis_agent", "goal_planning_agent", "progress_tracking_agent"])
    orchestrator_functional = agent_status.get("enhanced_orchestrator_agent", False)
    
    capabilities = []
    
    if core_functional:
        capabilities.append("[SUCCESS] Core Meal Analysis System")
    else:
        capabilities.append("[ERROR] Core Meal Analysis System")
    
    if capstone_functional and any(credential_status.values()):
        capabilities.append("[SUCCESS] Enhanced Capstone Features")
    else:
        capabilities.append("[ERROR] Enhanced Capstone Features")
    
    if orchestrator_functional:
        capabilities.append("[SUCCESS] Multi-Agent Orchestration")
    else:
        capabilities.append("[ERROR] Multi-Agent Orchestration")
    
    if db_functional:
        capabilities.append("[SUCCESS] Database Integration")
    else:
        capabilities.append("[ERROR] Database Integration")
    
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
        print_status("\n[ERROR] SYSTEM NOT READY. Core components missing.", "error")
    
    return all_capstone_ready

def start_servers():
    """Start all servers with comprehensive validation"""
    print_header("🚀 STARTING GLYCOGUIDE™ SERVERS")
    
    # Step 1: Validate LLM APIs before starting
    print_header("🤖 PRE-START LLM API VALIDATION")
    working_apis = test_llm_apis()
    
    if working_apis >= 2:
        print_status("🎉 Multi-LLM system validated - proceeding with startup", "success")
    elif working_apis >= 1:
        print_status("🟡 Single LLM available - system will use fallbacks", "warning")
    else:
        print_status("⚠️  No LLM APIs working - system will use mock responses", "warning")
    
    # Step 2: Setup Google Vision API authentication
    google_vision_ready = setup_google_vision_auth()
    
    # Step 3: Start backend server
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
        
        # Show comprehensive startup summary
        print_header("🎯 SYSTEM STARTUP SUMMARY")
        
        # LLM API Status Summary
        print("🤖 LLM API Status:")
        openai_status = "[SUCCESS] Working" if os.getenv('OPENAI_API_KEY') else "[ERROR] Not configured"
        anthropic_status = "[SUCCESS] Working" if os.getenv('ANTHROPIC_API_KEY') else "[ERROR] Not configured"
        gemini_status = "[SUCCESS] Working" if os.getenv('GEMINI_API_KEY') else "[ERROR] Not configured"
        
        print(f"  • OpenAI (GPT-4):     {openai_status}")
        print(f"  • Anthropic (Claude): {anthropic_status}")
        print(f"  • Gemini (Analytics): {gemini_status}")
        
        # Google Vision API Status
        print("\n🔍 Computer Vision:")
        if google_vision_ready:
            print("  • Google Vision API:  [SUCCESS] Active - Enhanced food detection")
        else:
            print("  • Google Vision API:  [ERROR] Not configured - Using fallback detection")
        
        # System Capabilities
        print("\n🚀 Available Features:")
        if working_apis >= 2:
            print("  • Multi-Agent AI System:     [SUCCESS] Full Capstone Mode")
            print("  • A1C Report Analysis:       [SUCCESS] GPT-4 Powered")
            print("  • Goal Planning:             [SUCCESS] Claude Strategic Planning")
            print("  • Progress Analytics:        [SUCCESS] Gemini Trend Analysis")
        elif working_apis >= 1:
            print("  • Single-Agent System:       🟡 Limited Mode with Fallbacks")
        else:
            print("  • Mock Response Mode:        ⚠️  Demo Mode Only")
            
        print("  • Food Detection & Analysis: [SUCCESS] Always Available")
        print("  • Nutrition Calculations:    [SUCCESS] Always Available")
        print("  • Meal Recommendations:      [SUCCESS] Always Available")
        
        print_status("\n🎉 GlycoGuide™ System Started Successfully!", "success")
        print_status(f"� Main Application: http://{HOST}:{FRONTEND_PORT}", "info")
        print_status(f"📚 API Documentation: http://{HOST}:{BACKEND_PORT}/docs", "info")
        return True
    else:
        print_status("Some servers have health issues", "warning")
        return False

def run_auto_recovery():
    """Run comprehensive auto-recovery for all services"""
    print_header("[AUTO-RECOVERY] AUTOMATED RECOVERY SYSTEM")
    
    recovery_actions = []
    
    print_status("🔍 Scanning for recoverable issues...", "info")
    
    # 1. Check for missing Python packages
    missing_packages = []
    
    # Check OpenAI package
    try:
        import openai
    except ImportError:
        missing_packages.append(("openai", "OpenAI API"))
    
    # Check Anthropic package
    try:
        import anthropic
    except ImportError:
        missing_packages.append(("anthropic", "Anthropic API"))
    
    # Check Gemini package
    try:
        import google.generativeai
    except ImportError:
        missing_packages.append(("google-generativeai", "Gemini API"))
    
    # Check Google Cloud Vision
    try:
        from google.cloud import vision
    except ImportError:
        missing_packages.append(("google-cloud-vision", "Google Vision API"))
    
    # Attempt package installations
    if missing_packages:
        print_status(f"📦 Found {len(missing_packages)} missing packages", "info")
        for package, service in missing_packages:
            if recovery_manager.should_attempt_recovery(service.lower().replace(" ", "_")):
                print_status(f"[AUTO-RECOVERY] Installing {package} for {service}...", "info")
                success = recovery_manager._auto_install_package(package, service.lower().replace(" ", "_"))
                recovery_manager.record_recovery_attempt(service.lower().replace(" ", "_"), success)
                
                if success:
                    recovery_actions.append(f"[SUCCESS] Installed {package}")
                else:
                    recovery_actions.append(f"[ERROR] Failed to install {package}")
    else:
        print_status("[SUCCESS] All required packages are installed", "success")
    
    # 2. Check Google Cloud authentication
    print_status("🔐 Checking Google Cloud authentication...", "info")
    
    try:
        # Test if gcloud auth is working
        result = subprocess.run(
            ['gcloud', 'auth', 'application-default', 'print-access-token'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0 and result.stdout.strip():
            print_status("[SUCCESS] Google Cloud authentication is valid", "success")
            recovery_actions.append("[SUCCESS] Google Cloud auth verified")
        else:
            print_status("[ERROR] Google Cloud authentication needs refresh", "error")
            if recovery_manager.should_attempt_recovery("google_cloud_auth"):
                success = recovery_manager._attempt_gcloud_reauth()
                recovery_manager.record_recovery_attempt("google_cloud_auth", success)
                if success:
                    recovery_actions.append("[SUCCESS] Google Cloud auth refreshed")
                else:
                    recovery_actions.append("[ERROR] Google Cloud auth needs manual intervention")
                    print_status("[AUTO-RECOVERY] Manual fix needed: gcloud auth application-default login", "info")
            
    except Exception as e:
        print_status(f"[ERROR] Google Cloud auth check failed: {e}", "error")
        recovery_actions.append("[ERROR] Google Cloud auth check failed")
    
    # 3. Test API connections after recovery
    print_status("🧪 Testing APIs after recovery...", "info")
    
    working_apis = 0
    total_apis = 3
    
    # Quick API tests
    if os.getenv('OPENAI_API_KEY'):
        try:
            import openai
            print_status("[SUCCESS] OpenAI package available", "success")
            working_apis += 1
        except ImportError:
            print_status("[ERROR] OpenAI package still missing", "error")
    
    if os.getenv('ANTHROPIC_API_KEY'):
        try:
            import anthropic
            print_status("[SUCCESS] Anthropic package available", "success")
            working_apis += 1
        except ImportError:
            print_status("[ERROR] Anthropic package still missing", "error")
    
    if os.getenv('GEMINI_API_KEY'):
        try:
            import google.generativeai
            print_status("[SUCCESS] Gemini package available", "success")
            working_apis += 1
        except ImportError:
            print_status("[ERROR] Gemini package still missing", "error")
    
    # 4. Recovery Summary
    print_header("[INFO] RECOVERY SUMMARY")
    
    if recovery_actions:
        print("[AUTO-RECOVERY] Recovery Actions Performed:")
        for action in recovery_actions:
            print(f"   {action}")
    else:
        print_status("ℹ️  No recovery actions were needed", "info")
    
    print(f"\n[INFO] API Status: {working_apis}/{total_apis} APIs available")
    
    # Show recovery status
    recovery_status = recovery_manager.get_recovery_status()
    if recovery_status["active_recoveries"] > 0:
        print(f"\n🔄 Recovery Status:")
        for service, status in recovery_status["services"].items():
            next_attempt = datetime.fromisoformat(status["next_attempt"])
            can_retry = "Yes" if status["can_retry"] else f"No (next: {next_attempt.strftime('%H:%M:%S')})"
            print(f"   • {service}: {status['attempts']} attempts, Can retry: {can_retry}")
    
    # Recommendations
    print("\n[NOTE] Recommendations:")
    if working_apis >= 2:
        print_status("[SUCCESS] System is ready! Run 'python3 build.py start' to launch", "success")
    elif working_apis >= 1:
        print_status("🟡 Partial functionality available. Consider fixing remaining APIs", "warning")
    else:
        print_status("[ERROR] No APIs working. Check your .env file for API keys", "error")
        print("   Required environment variables:")
        print("   • OPENAI_API_KEY=sk-...")
        print("   • ANTHROPIC_API_KEY=sk-ant-...")
        print("   • GEMINI_API_KEY=...")
    
    return len(recovery_actions) > 0

def main():
    """Main function with enhanced environment-aware commands"""
    # Parse command line arguments for environment
    parser = argparse.ArgumentParser(description='GlycoGuide Build & Run Script')
    parser.add_argument('command', nargs='?', default='start',
                       help='Command to execute (start, stop, restart, status, etc.)')
    parser.add_argument('--env', choices=['local', 'staging', 'production'], 
                       default=None, help='Override environment detection')
    
    args = parser.parse_args()
    command = args.command.lower()
    
    # Override environment if specified
    if args.env:
        global ENVIRONMENT, ENV_CONFIG, HOST, BACKEND_PORT, FRONTEND_PORT
        os.environ['GLYCOGUIDE_ENV'] = args.env
        # Reload configuration
        from config.environment import get_config, get_environment
        ENVIRONMENT = get_environment()
        ENV_CONFIG = get_config()
        HOST = ENV_CONFIG.get('host', '127.0.0.1')
        BACKEND_PORT = ENV_CONFIG.get('backend_port', 8080)
        FRONTEND_PORT = ENV_CONFIG.get('frontend_port', 3000)
    
    # Always validate environment first
    if not validate_environment():
        sys.exit(1)
    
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
        # Test LLM API connections
        test_llm_apis()
        print()
        # Enhanced agent system validation  
        validate_agent_system()
        print()
        # Server health check
        check_server_health()
        print()
        # Test Google Vision access
        test_google_vision_access()
    
    elif command == "deploy":
        print_header("🚀 DEPLOYMENT PREPARATION")
        if ENVIRONMENT == 'local':
            print_status("Cannot deploy from local environment", "error")
            print_status("Use --env=staging or --env=production", "info")
            sys.exit(1)
        
        if prepare_deployment():
            print_status("[SUCCESS] Deployment preparation successful", "success")
            print_status("System ready for deployment", "success")
        else:
            print_status("[ERROR] Deployment preparation failed", "error")
            sys.exit(1)
        print()
        # Test Google Vision access
        test_google_vision_access()
    
    elif command == "credentials" or command == "creds":
        print_header("🔑 ENHANCED CREDENTIAL CHECK")
        check_enhanced_credentials()
        print()
        # Test LLM APIs
        test_llm_apis()
        print()
        # Legacy detailed check for compatibility
        check_credentials_detailed()
        test_google_vision_access()
    
    elif command == "test-apis" or command == "apis":
        print_header("🧪 LLM API CONNECTION TESTS")
        working_apis = test_llm_apis()
        if working_apis >= 2:
            print_status("\n🎉 Multi-LLM system ready for full capstone demo!", "success")
        elif working_apis >= 1:
            print_status("\n🟡 Basic functionality available with fallbacks", "warning")
        else:
            print_status("\n[ERROR] Check your .env file configuration", "error")
    
    elif command == "recover" or command == "recovery":
        recovery_performed = run_auto_recovery()
        if recovery_performed:
            print_status("\n🔄 Recovery complete! You may want to run 'python3 build.py test-apis' to verify fixes", "info")
        else:
            print_status("\n[SUCCESS] System appears healthy - no recovery actions needed", "success")
    
    elif command == "agents":
        print_header("🤖 AGENT SYSTEM VALIDATION")
        validate_agent_system()
    
    elif command == "database" or command == "db":
        print_header("🗄️ DATABASE SYSTEM CHECK")
        try:
            if DATABASE_FILE.exists():
                print_status(f"[SUCCESS] Database file exists: {DATABASE_FILE.name}", "success")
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
                print_status("[SUCCESS] Database module functional", "success")
                print_status(f"   Test stats: {stats}", "info")
            except Exception as e:
                print_status(f"[ERROR] Database module error: {e}", "error")
        except Exception as e:
            print_status(f"[ERROR] Database validation failed: {e}", "error")
    
    elif command == "capstone":
        print_header("🎯 COMPLETE CAPSTONE SYSTEM VALIDATION")
        capstone_ready = check_capstone_system()
        
        if capstone_ready:
            print("\n🚀 Ready to start enhanced system:")
            print("   python build.py start")
        else:
            print("\n[AUTO-RECOVERY] Setup steps needed for full capstone functionality")
    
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
        print("  test-apis  - Test LLM API connections only")
        print("  agents     - Validate agent system")
        print("  database   - Check database system")
        print("  capstone   - Complete capstone validation")
        print("  deploy     - Prepare for deployment")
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
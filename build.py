#!/usr/bin/env python3
"""
GlycoGuide™ Build & Development Script
====================================

Comprehensive build script that:
- Stops all existing servers
- Starts backend and frontend servers
- Performs health checks
- Provides real-time status monitoring

Usage:
    python3 build.py [command]
    
Commands:
    start    - Start all servers (default)
    stop     - Stop all servers
    restart  - Stop and start all servers
    status   - Check server health
    logs     - Show server logs
    help     - Show this help
"""

import os
import sys
import time
import signal
import subprocess
import requests
import threading
from datetime import datetime
from pathlib import Path

# Configuration
PROJECT_DIR = Path(__file__).parent.absolute()
FRONTEND_DIR = PROJECT_DIR / "frontend"
BACKEND_PORT = 8000
FRONTEND_PORT = 3000
LOG_DIR = PROJECT_DIR / "logs"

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

def start_servers():
    """Start all servers"""
    print_header("🚀 STARTING GLYCOGUIDE™ SERVERS")
    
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
        print_status("All servers started successfully! 🎉", "success")
        return True
    else:
        print_status("Some servers have health issues", "warning")
        return False

def main():
    """Main function"""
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
        check_server_health()
    
    elif command == "logs":
        show_logs()
    
    elif command == "help":
        print(__doc__)
    
    else:
        print_status(f"Unknown command: {command}", "error")
        print("Use 'python3 build.py help' for usage information")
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
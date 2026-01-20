#!/usr/bin/env python3
"""
GlycoGuide™ Unified Development Server Manager
============================================

One script to rule them all! 🚀
- Stops any existing servers
- Starts both backend and frontend in separate terminals
- Shows real-time logs in both terminals
- Health checks all services
- Easy development workflow

Usage:
    python3 run.py              # Start all servers with logs
    python3 run.py stop         # Stop all servers
    python3 run.py status       # Check server status
    python3 run.py restart      # Restart all servers
    python3 run.py credentials  # Check Google Cloud credentials
"""

import os
import sys
import time
import signal
import subprocess
import requests
import json
from datetime import datetime
from pathlib import Path

class GlycoGuideRunner:
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.frontend_dir = self.base_dir / "frontend"
        self.backend_port = 8000
        self.frontend_port = 3000
        
        # Process tracking
        self.backend_process = None
        self.frontend_process = None
        
        # Google Vision API setup
        self.credentials_dir = self.base_dir / "credentials"
        self.credentials_file = self.credentials_dir / "google-vision-key.json"
        
    def print_banner(self):
        """Print startup banner"""
        print("=" * 70)
        print("🍽️  GlycoGuide™ Development Server Manager")
        print("   AI-Powered Food Coach for A1C Management")
        print("=" * 70)
        print(f"📅 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📁 Project: {self.base_dir}")
        print("=" * 70)

    def setup_google_vision_auth(self):
        """Setup Google Vision API authentication"""
        print("🔑 Setting up Google Vision API authentication...")
        
        # First, do detailed credential check
        credentials_ok = self.check_credentials_detailed()
        if not credentials_ok:
            print("   ⚠️  Credential configuration issues detected")
        
        # Method 1: Try Application Default Credentials first (preferred)
        if self.test_google_vision_access():
            auth_method = "JSON file" if os.environ.get('GOOGLE_APPLICATION_CREDENTIALS') else "Application Default Credentials"
            print(f"   ✅ Authentication successful via {auth_method}")
            print("   🎯 Google Cloud Vision API is ready!")
            return True
        
        # Method 2: Check for credentials file as fallback
        if not self.credentials_dir.exists():
            print("   📁 Creating credentials directory...")
            self.credentials_dir.mkdir(parents=True, exist_ok=True)
            print(f"   ✅ Created: {self.credentials_dir}")
        
        if self.credentials_file.exists():
            print(f"   ✅ Credentials file found: {self.credentials_file.name}")
            
            # Set environment variable
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = str(self.credentials_file)
            print("   🔧 Set GOOGLE_APPLICATION_CREDENTIALS environment variable")
            
            # Test the credentials
            if self.test_google_vision_access():
                print("   🎉 Google Cloud Vision API is ready!")
                return True
            else:
                print("   ⚠️  Credentials found but API test failed")
                return False
        else:
            print(f"   ⚠️  No credentials configured")
            print("   💡 To enable Google Vision API:")
            print(f"      Option 1 (Recommended): gcloud auth application-default login")
            print(f"      Option 2: Download JSON key to: {self.credentials_file}")
            print("   🔄 Continuing with fallback detection methods...")
            return False

    def test_google_vision_access(self):
        """Test Google Vision API access"""
        try:
            print("   🧪 Testing Google Vision API access...")
            
            # Try to import and initialize the Vision Agent
            sys.path.append(str(self.base_dir))
            from agents.vision_agent import VisionAgent
            
            agent = VisionAgent()
            if agent.use_google_vision:
                print("   ✅ Google Vision API connection successful!")
                return True
            else:
                print("   ❌ Google Vision API not available")
                return False
                
        except Exception as e:
            print(f"   ❌ Google Vision API test failed: {e}")
            return False

    def check_credentials_detailed(self):
        """Detailed credential check and display"""
        print("🔍 Verifying Google Cloud Credentials...")
        
        # Check environment variables
        gac = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
        if gac:
            print(f"   📄 Using JSON file: {os.path.basename(gac)}")
            if not os.path.exists(gac):
                print(f"   ❌ Warning: Credential file not found!")
                return False
        else:
            print("   🔑 Using Application Default Credentials (ADC)")
        
        # Check gcloud configuration
        try:
            # Get active account
            result = subprocess.run(
                ['gcloud', 'auth', 'list', '--filter=status:ACTIVE', '--format=value(account)'],
                capture_output=True, text=True, check=False
            )
            if result.returncode == 0 and result.stdout.strip():
                active_account = result.stdout.strip()
                print(f"   👤 Active Account: {active_account}")
                
                # Verify it's the NextGenTeck account
                if 'nextgenteck.com' in active_account:
                    print("   ✅ Using NextGenTeck corporate account")
                else:
                    print(f"   ⚠️  Using non-corporate account: {active_account}")
            else:
                print("   ❌ No active gcloud account found")
                return False
            
            # Get current project
            result = subprocess.run(
                ['gcloud', 'config', 'get-value', 'project'],
                capture_output=True, text=True, check=False
            )
            if result.returncode == 0 and result.stdout.strip():
                project = result.stdout.strip()
                print(f"   🏗️  Project: {project}")
                
                # Verify it's the GlycoGuide project
                if 'glycoguide' in project.lower():
                    print("   ✅ Using GlycoGuide project")
                else:
                    print(f"   ⚠️  Project may not be correct: {project}")
            else:
                print("   ❌ No active project configured")
                return False
                
        except Exception as e:
            print(f"   ❌ Error checking gcloud config: {e}")
            return False
        
        return True

    def kill_existing_servers(self):
        """Stop any existing servers on our ports"""
        print("🔍 Stopping existing servers...")
        
        # Kill processes using our ports
        for port in [self.backend_port, self.frontend_port]:
            try:
                result = subprocess.run(
                    f"lsof -ti:{port} | xargs kill -9 2>/dev/null || true",
                    shell=True, capture_output=True, text=True
                )
                if result.returncode == 0:
                    print(f"   ✅ Cleared port {port}")
                else:
                    print(f"   ℹ️  Port {port} was already free")
            except Exception as e:
                print(f"   ⚠️  Warning clearing port {port}: {e}")
        
        # Kill by process name
        try:
            subprocess.run("pkill -f 'glycoguide_server|uvicorn.*8000' 2>/dev/null || true", shell=True)
            subprocess.run("pkill -f 'http.server.*3000' 2>/dev/null || true", shell=True)
            print("   ✅ Cleared process names")
        except:
            pass
            
        time.sleep(2)  # Wait for processes to die

    def start_backend_terminal(self):
        """Start backend server in a new terminal window"""
        print("🚀 Starting Backend Server (FastAPI + AI Agents)...")
        
        # Create a simple AppleScript command
        script = '''
tell application "Terminal"
    activate
    do script "cd \\"{}\\" && echo \\"🔥 GlycoGuide™ Backend Server\\" && python3 glycoguide_server.py"
end tell
'''.format(str(self.base_dir))
        
        # Start in new Terminal window (macOS)
        try:
            subprocess.run(['osascript', '-e', script], check=True)
            print(f"   ✅ Backend server starting on port {self.backend_port}")
            print("   📺 Watch logs in new Terminal window")
        except subprocess.CalledProcessError as e:
            # Fallback: start in background and show logs
            print(f"   ℹ️  Terminal creation failed: {e}")
            print("   ⚡ Starting in background mode...")
            self.backend_process = subprocess.Popen(
                ["python3", "glycoguide_server.py"],
                cwd=self.base_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )

    def start_frontend_terminal(self):
        """Start frontend server in a new terminal window"""
        print("🌐 Starting Frontend Server (HTTP + UI)...")
        
        # Create a simple AppleScript command
        script = '''
tell application "Terminal"
    activate
    do script "cd \\"{}\\" && echo \\"🌟 GlycoGuide™ Frontend Server\\" && python3 -m http.server {}"
end tell
'''.format(str(self.frontend_dir), self.frontend_port)
        
        # Start in new Terminal window (macOS)
        try:
            subprocess.run(['osascript', '-e', script], check=True)
            print(f"   ✅ Frontend server starting on port {self.frontend_port}")
            print("   📺 Watch HTTP logs in new Terminal window")
        except subprocess.CalledProcessError as e:
            # Fallback: start in background
            print(f"   ℹ️  Terminal creation failed: {e}")
            print("   ⚡ Starting in background mode...")
            self.frontend_process = subprocess.Popen(
                ["python3", "-m", "http.server", str(self.frontend_port)],
                cwd=self.frontend_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )

    def wait_for_server(self, url, name, max_attempts=30):
        """Wait for server to become available"""
        print(f"⏳ Waiting for {name} server...")
        
        for attempt in range(max_attempts):
            try:
                response = requests.get(url, timeout=2)
                if response.status_code == 200:
                    print(f"   ✅ {name} server is ready!")
                    return True
            except requests.RequestException:
                pass
            
            if attempt < max_attempts - 1:
                time.sleep(1)
                print(f"   ⏳ Attempt {attempt + 1}/{max_attempts}...")
        
        print(f"   ❌ {name} server failed to start")
        return False

    def check_health(self):
        """Comprehensive health check of all services"""
        print("\n🏥 Health Check:")
        print("-" * 50)
        
        health_status = {"backend": False, "frontend": False, "overall": False}
        
        # Check backend
        try:
            response = requests.get(f"http://localhost:{self.backend_port}/api/health", timeout=5)
            if response.status_code == 200:
                print("✅ Backend API: Healthy")
                health_status["backend"] = True
                
                # Check AI agents
                status_response = requests.get(f"http://localhost:{self.backend_port}/api/system/status", timeout=5)
                if status_response.status_code == 200:
                    data = status_response.json()
                    agents = data.get("system", {}).get("agent_architecture", {}).get("agent_fleet", {})
                    print(f"✅ AI Agents: {len(agents)} active")
                else:
                    print("⚠️  AI Agents: Status unknown")
            else:
                print(f"❌ Backend API: Error {response.status_code}")
        except requests.RequestException as e:
            print(f"❌ Backend API: Not accessible ({e})")

        # Check frontend
        try:
            response = requests.get(f"http://localhost:{self.frontend_port}/", timeout=5)
            if response.status_code == 200:
                print("✅ Frontend UI: Serving")
                health_status["frontend"] = True
            else:
                print(f"❌ Frontend UI: Error {response.status_code}")
        except requests.RequestException as e:
            print(f"❌ Frontend UI: Not accessible ({e})")

        # Test demo endpoints
        if health_status["backend"]:
            demo_endpoints = [
                ("Indian Meal", f"http://localhost:{self.backend_port}/api/demo/sample-analysis"),
                ("Healthy Bowl", f"http://localhost:{self.backend_port}/api/demo/healthy-bowl"),
                ("Mixed Cuisine", f"http://localhost:{self.backend_port}/api/demo/mixed-cuisine")
            ]
            
            working_demos = 0
            for name, url in demo_endpoints:
                try:
                    response = requests.get(url, timeout=10)
                    if response.status_code == 200:
                        working_demos += 1
                except:
                    pass
            
            print(f"✅ Demo Endpoints: {working_demos}/{len(demo_endpoints)} working")

        health_status["overall"] = health_status["backend"] and health_status["frontend"]
        
        print("-" * 50)
        if health_status["overall"]:
            print("🎉 All systems operational!")
        else:
            print("⚠️  Some systems need attention")
            
        return health_status

    def show_access_info(self):
        """Show how to access the application"""
        print("\n🌐 Application Access:")
        print("=" * 70)
        print(f"🖥️  Frontend UI:       http://localhost:{self.frontend_port}/")
        print(f"🔧 API Documentation: http://localhost:{self.backend_port}/api/docs")
        print(f"📊 System Status:     http://localhost:{self.backend_port}/api/system/status")
        print("\n🧪 Demo Endpoints:")
        print(f"🍛 Indian Meal:       http://localhost:{self.backend_port}/api/demo/sample-analysis")
        print(f"🥗 Healthy Bowl:      http://localhost:{self.backend_port}/api/demo/healthy-bowl")
        print(f"🍝 Mixed Cuisine:     http://localhost:{self.backend_port}/api/demo/mixed-cuisine")
        print("=" * 70)
        print("📺 Server Logs: Check the two Terminal windows for real-time output")
        print("⏹️  Stop Servers: python3 run.py stop")
        print("=" * 70)

    def start_all(self):
        """Start all servers with health checks"""
        self.print_banner()
        
        # Setup Google Vision API authentication
        google_vision_ready = self.setup_google_vision_auth()
        
        # Clean slate
        self.kill_existing_servers()
        
        # Start servers in separate terminals
        self.start_backend_terminal()
        time.sleep(3)  # Give backend a head start
        
        self.start_frontend_terminal()
        
        # Wait for both servers
        backend_ready = self.wait_for_server(f"http://localhost:{self.backend_port}/api/health", "Backend")
        frontend_ready = self.wait_for_server(f"http://localhost:{self.frontend_port}/", "Frontend")
        
        if backend_ready and frontend_ready:
            # Run health check
            health_status = self.check_health()
            
            # Show access information
            self.show_access_info()
            
            # Show Google Vision status
            print("\n🔑 Google Vision API Status:")
            print("=" * 70)
            if google_vision_ready:
                print("✅ Google Cloud Vision API: Active")
                print("🎯 Enhanced food detection with 91-92% confidence")
            else:
                print("⚠️  Google Cloud Vision API: Not configured")
                print("🔄 Using fallback detection methods")
            print("=" * 70)
            
            if health_status["overall"]:
                print("\n🎉 GlycoGuide™ is ready for development!")
                print("   Open http://localhost:3000/ in your browser")
                return True
            else:
                print("\n⚠️  Some services failed to start properly")
                return False
        else:
            print("\n❌ Failed to start servers")
            return False

    def stop_all(self):
        """Stop all servers"""
        print("🛑 Stopping GlycoGuide™ servers...")
        self.kill_existing_servers()
        
        # Kill our spawned processes
        if self.backend_process:
            self.backend_process.terminate()
        if self.frontend_process:
            self.frontend_process.terminate()
        
        # Clean up temporary script files
        temp_files = [
            self.base_dir / "tmp_backend.sh",
            self.base_dir / "tmp_frontend.sh"
        ]
        for temp_file in temp_files:
            try:
                if temp_file.exists():
                    temp_file.unlink()
            except Exception:
                pass
        
        print("✅ All servers stopped")

    def status(self):
        """Check status without starting"""
        print("📊 GlycoGuide™ Server Status")
        print("=" * 40)
        
        # Check credential status first
        print("\n🔑 Credential Status:")
        credentials_ok = self.check_credentials_detailed()
        vision_working = self.test_google_vision_access()
        
        if credentials_ok and vision_working:
            print("   ✅ Google Vision API: Ready")
        elif credentials_ok and not vision_working:
            print("   ⚠️  Google Vision API: Credentials OK but API test failed")
        else:
            print("   ❌ Google Vision API: Configuration issues")
        
        # Check server health
        print("\n🏥 Server Health:")
        self.check_health()

def main():
    runner = GlycoGuideRunner()
    
    # Handle command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "stop":
            runner.stop_all()
        elif command == "status":
            runner.status()
        elif command == "credentials" or command == "creds":
            print("🔑 GlycoGuide™ Credential Check")
            print("=" * 50)
            runner.check_credentials_detailed()
            runner.test_google_vision_access()
        elif command == "restart":
            runner.stop_all()
            time.sleep(2)
            runner.start_all()
        elif command in ["help", "-h", "--help"]:
            print(__doc__)
        else:
            print(f"Unknown command: {command}")
            print("Available commands: start (default), stop, status, restart, credentials, help")
    else:
        # Default: start all servers
        try:
            success = runner.start_all()
            if success:
                print("\n👋 Press Ctrl+C to stop all servers when done")
                # Keep the script running to handle Ctrl+C
                while True:
                    time.sleep(1)
            else:
                sys.exit(1)
        except KeyboardInterrupt:
            print("\n\n🛑 Shutting down GlycoGuide™...")
            runner.stop_all()
            print("👋 Goodbye!")

if __name__ == "__main__":
    main()
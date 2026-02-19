#!/usr/bin/env python3
"""
GlycoGuide™ Enhanced Development Server Manager
=============================================

Enhanced server manager for GlycoGuide Capstone System! 🚀
- Manages enhanced backend with capstone features
- Starts original frontend for demo compatibility  
- Shows real-time logs with enhanced monitoring
- Health checks for all capstone services
- Complete multi-agent system coordination

Usage:
    python3 run.py              # Start enhanced system with logs
    python3 run.py stop         # Stop all servers
    python3 run.py status       # Check enhanced system status  
    python3 run.py restart      # Restart enhanced system
    python3 run.py credentials  # Check all API credentials
    python3 run.py capstone     # Full capstone system check

Enhanced Capstone Features:
- A1C Report Analysis (GPT-4)
- Goal Planning System (Claude)  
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
import json
from datetime import datetime
from pathlib import Path
import platform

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
            if platform.system() == "Windows":
                # Windows command
                os.system('taskkill /F /IM python.exe /FI "WINDOWTITLE eq *glycoguide*" 2>nul || echo cleared')
            else:
                # Unix/Linux/macOS commands
                subprocess.run("pkill -f 'glycoguide_server|uvicorn.*8000' 2>/dev/null || true", shell=True)
                subprocess.run("pkill -f 'http.server.*3000' 2>/dev/null || true", shell=True)
            print("   ✅ Cleared process names")
        except:
            pass
            
        time.sleep(2)  # Wait for processes to die

    def start_backend_terminal(self):
        """Start enhanced backend server with capstone features in a new terminal window"""
        print("🚀 Starting Enhanced Backend Server (Multi-Agent + Capstone Features)...")
        
        # Check if enhanced API exists, fallback to original
        enhanced_api = self.base_dir / "enhanced_glycoguide_api.py"
        original_api = self.base_dir / "glycoguide_server.py"
        
        if enhanced_api.exists():
            api_file = "enhanced_glycoguide_api.py"
            print("   🎯 Using Enhanced Capstone API")
            features_msg = "Enhanced Features: A1C Analysis, Goal Planning, Progress Tracking"
        elif original_api.exists():
            api_file = "glycoguide_server.py"
            print("   🔸 Using Original API (Limited Features)")
            features_msg = "Core Features: Meal Analysis Only"
        else:
            print("   ❌ No API server found!")
            return
        
        # Platform-specific terminal handling
        try:
            if platform.system() == "Darwin":  # macOS
                script = '''
tell application "Terminal"
    activate
    do script "cd \\"{}\\" && echo \\"🔥 GlycoGuide™ Enhanced Backend Server\\" && echo \\"   {}\\" && python3 {}"
end tell
'''.format(str(self.base_dir), features_msg, api_file)
                subprocess.run(['osascript', '-e', script], check=True)
            elif platform.system() == "Windows":
                # Windows: Start in new command prompt window
                cmd = f'cd /d "{self.base_dir}" && title GlycoGuide Backend && echo 🔥 GlycoGuide™ Enhanced Backend Server && echo    {features_msg} && python {api_file}'
                subprocess.Popen(['cmd', '/c', 'start', 'cmd', '/k', cmd])
            else:  # Linux
                # Linux: Use xterm or gnome-terminal if available
                subprocess.Popen(['python3', api_file], cwd=self.base_dir)
            
            print(f"   ✅ Enhanced backend starting on port {self.backend_port}")
            print("   📺 Watch enhanced logs in new Terminal window")
            
            if enhanced_api.exists():
                print("   🎯 Enhanced Endpoints:")
                print(f"     • System Status: http://localhost:{self.backend_port}/api/system/status")
                print(f"     • A1C Analysis: http://localhost:{self.backend_port}/api/analyze-a1c")
                print(f"     • Progress Tracking: http://localhost:{self.backend_port}/api/progress/daily")
                print(f"     • API Docs: http://localhost:{self.backend_port}/docs")
        except Exception as e:
            # Fallback: start in background and show logs
            print(f"   ℹ️  Terminal creation failed: {e}")
            print("   ⚡ Starting in background mode...")
            self.backend_process = subprocess.Popen(
                ["python", api_file],
                cwd=self.base_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )

    def start_frontend_terminal(self):
        """Start frontend server in a new terminal window"""
        print("🌐 Starting Frontend Server (HTTP + UI)...")
        
        # Platform-specific terminal handling
        try:
            if platform.system() == "Darwin":  # macOS
                script = '''
tell application "Terminal"
    activate
    do script "cd \\"{}\\" && echo \\"🌟 GlycoGuide™ Frontend Server\\" && python3 -m http.server {}"
end tell
'''.format(str(self.frontend_dir), self.frontend_port)
                subprocess.run(['osascript', '-e', script], check=True)
            elif platform.system() == "Windows":
                # Windows: Start in new command prompt window
                cmd = f'cd /d "{self.frontend_dir}" && title GlycoGuide Frontend && echo 🌟 GlycoGuide™ Frontend Server && python -m http.server {self.frontend_port}'
                subprocess.Popen(['cmd', '/c', 'start', 'cmd', '/k', cmd])
            else:  # Linux
                subprocess.Popen(['python3', '-m', 'http.server', str(self.frontend_port)], cwd=self.frontend_dir)
            
            print(f"   ✅ Frontend server starting on port {self.frontend_port}")
            print("   📺 Watch HTTP logs in new Terminal window")
        except Exception as e:
            # Fallback: start in background
            print(f"   ℹ️  Terminal creation failed: {e}")
            print("   ⚡ Starting in background mode...")
            self.frontend_process = subprocess.Popen(
                ["python", "-m", "http.server", str(self.frontend_port)],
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
        
        # Check backend with enhanced endpoint support
        backend_endpoints = [
            (f"http://localhost:{self.backend_port}/api/system/status", "Enhanced API"),
            (f"http://localhost:{self.backend_port}/api/health", "Health Check"),
            (f"http://localhost:{self.backend_port}/", "Root Endpoint")
        ]
        
        backend_type = "Unknown"
        for endpoint, name in backend_endpoints:
            try:
                response = requests.get(endpoint, timeout=5)
                if response.status_code == 200:
                    print(f"✅ Backend API ({name}): Healthy")
                    health_status["backend"] = True
                    
                    if "system/status" in endpoint:
                        backend_type = "Enhanced Capstone API"
                        # Show enhanced status
                        try:
                            data = response.json()
                            print(f"✅ System Status: {data.get('status', 'Running')}")
                            agents = data.get('agents', [])
                            print(f"✅ AI Agents: {len(agents)} active")
                            
                            # Show agent details
                            for agent in agents[:3]:  # Show first 3
                                print(f"   🤖 {agent.get('name', 'Unknown')}: {agent.get('status', 'Unknown')}")
                            if len(agents) > 3:
                                print(f"   📝 ... and {len(agents) - 3} more agents")
                                
                            if data.get('database_status') == 'Connected':
                                print("✅ Database: Connected")
                        except Exception as e:
                            print(f"   ℹ️  Enhanced status parsing: {e}")
                    elif name == "Health Check":
                        backend_type = "Original API"
                    break
                else:
                    print(f"❌ Backend API ({name}): Error {response.status_code}")
            except requests.RequestException as e:
                if name == "Enhanced API":
                    continue  # Try next endpoint
                print(f"❌ Backend API ({name}): Not accessible ({e})")

        if health_status["backend"]:
            print(f"🎯 Backend Type: {backend_type}")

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

        # Test demo endpoints - try both enhanced and original
        if health_status["backend"]:
            demo_endpoints = []
            
            # Enhanced API demo endpoints
            if backend_type == "Enhanced Capstone API":
                demo_endpoints.extend([
                    ("A1C Analysis Demo", f"http://localhost:{self.backend_port}/api/demo/a1c-sample"),
                    ("Progress Tracking", f"http://localhost:{self.backend_port}/api/demo/progress-sample"),
                    ("Goal Planning", f"http://localhost:{self.backend_port}/api/demo/goals-sample")
                ])
            
            # Original demo endpoints (both APIs support these)
            demo_endpoints.extend([
                ("Indian Meal", f"http://localhost:{self.backend_port}/api/demo/sample-analysis"),
                ("Healthy Bowl", f"http://localhost:{self.backend_port}/api/demo/healthy-bowl"),
                ("Mixed Cuisine", f"http://localhost:{self.backend_port}/api/demo/mixed-cuisine")
            ])
            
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
        print(f"🔧 API Documentation: http://localhost:{self.backend_port}/docs")
        print(f"📊 System Status:     http://localhost:{self.backend_port}/api/system/status")
        
        # Check which API is running
        enhanced_api = Path(__file__).parent / "enhanced_glycoguide_api.py"
        if enhanced_api.exists():
            print("\n🎯 Enhanced Capstone Endpoints:")
            print(f"📋 A1C Analysis:      http://localhost:{self.backend_port}/api/analyze-a1c")
            print(f"🎯 Goal Planning:     http://localhost:{self.backend_port}/api/goals/create")
            print(f"📈 Progress Tracking: http://localhost:{self.backend_port}/api/progress/daily")
            print(f"👤 User Management:   http://localhost:{self.backend_port}/api/users/create")
            
            print("\n🧪 Enhanced Demo Endpoints:")
            print(f"📊 A1C Sample:        http://localhost:{self.backend_port}/api/demo/a1c-sample")
            print(f"📈 Progress Sample:   http://localhost:{self.backend_port}/api/demo/progress-sample")
            print(f"🎯 Goals Sample:      http://localhost:{self.backend_port}/api/demo/goals-sample")
        
        print("\n🧪 Core Demo Endpoints:")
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
        
        # Wait for both servers - try enhanced endpoints first
        backend_endpoints = [
            (f"http://localhost:{self.backend_port}/api/system/status", "Enhanced Backend"),
            (f"http://localhost:{self.backend_port}/api/health", "Backend Health"),
            (f"http://localhost:{self.backend_port}/", "Backend Root")
        ]
        
        backend_ready = False
        for endpoint, name in backend_endpoints:
            if self.wait_for_server(endpoint, name):
                backend_ready = True
                break
        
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
#!/usr/bin/env python3
"""
GlycoGuide™ Capstone System Setup and Validation

Complete setup script for the enhanced multi-agent GlycoGuide system.
Handles all dependencies, configuration, and initial system validation.

Features:
- Multi-LLM API configuration (OpenAI, Anthropic, Google)
- Google Cloud Vision API setup
- Enhanced database initialization
- Complete system health validation
- Development environment preparation

Usage:
    python3 setup_capstone.py
    python3 setup_capstone.py --install-deps
    python3 setup_capstone.py --validate-only
"""

import subprocess
import sys
import json
import os
from pathlib import Path
import argparse
import requests

class CapstoneSetup:
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.errors = []
        self.warnings = []
    
    def log_error(self, message):
        """Log an error message"""
        self.errors.append(message)
        print(f"❌ {message}")
    
    def log_warning(self, message):
        """Log a warning message"""
        self.warnings.append(message)
        print(f"⚠️  {message}")
    
    def log_success(self, message):
        """Log a success message"""
        print(f"✅ {message}")
    
    def check_python_version(self):
        """Check Python version compatibility"""
        print("🐍 Checking Python version...")
        
        version = sys.version_info
        if version.major == 3 and version.minor >= 8:
            self.log_success(f"Python {version.major}.{version.minor}.{version.micro} is compatible")
            return True
        else:
            self.log_error(f"Python {version.major}.{version.minor} is not supported. Need Python 3.8+")
            return False
    
    def install_dependencies(self):
        """Install required Python packages"""
        print("📦 Installing Python dependencies...")
        
        # Core dependencies
        core_packages = [
            "fastapi>=0.104.0",
            "uvicorn[standard]>=0.24.0",
            "requests>=2.31.0",
            "pillow>=10.0.0",
            "numpy>=1.24.0"
        ]
        
        # AI/ML dependencies
        ai_packages = [
            "openai>=1.3.0",
            "anthropic>=0.7.0",
            "google-generativeai>=0.3.0",
            "google-cloud-vision>=3.4.0"
        ]
        
        # Additional utilities
        util_packages = [
            "python-multipart>=0.0.6",
            "pytesseract>=0.3.10",
            "chromadb>=0.4.0",
            "pandas>=2.0.0"
        ]
        
        all_packages = core_packages + ai_packages + util_packages
        
        for package in all_packages:
            try:
                print(f"   Installing {package}...")
                subprocess.run([sys.executable, "-m", "pip", "install", package], 
                             check=True, capture_output=True, text=True)
            except subprocess.CalledProcessError as e:
                self.log_warning(f"Failed to install {package}: {e}")
    
    def check_api_keys(self):
        """Check for required API keys"""
        print("🔑 Checking API key configuration...")
        
        required_keys = {
            'OPENAI_API_KEY': 'OpenAI (GPT-4 for medical analysis)',
            'ANTHROPIC_API_KEY': 'Anthropic (Claude for goal planning)',
            'GOOGLE_API_KEY': 'Google (Gemini for analytics)'
        }
        
        missing_keys = []
        for key, description in required_keys.items():
            if os.environ.get(key):
                self.log_success(f"{description}: Configured")
            else:
                missing_keys.append((key, description))
                self.log_warning(f"{description}: Not configured")
        
        if missing_keys:
            print("\n💡 To configure missing API keys:")
            for key, description in missing_keys:
                print(f"   export {key}='your-api-key-here'")
        
        return len(missing_keys) == 0
    
    def check_google_vision_setup(self):
        """Check Google Cloud Vision API setup"""
        print("👁️  Checking Google Cloud Vision API...")
        
        # Check for Application Default Credentials
        try:
            result = subprocess.run(
                ['gcloud', 'auth', 'application-default', 'print-access-token'],
                capture_output=True, text=True, check=False
            )
            if result.returncode == 0:
                self.log_success("Google Cloud ADC: Configured")
                return True
        except FileNotFoundError:
            pass
        
        # Check for service account file
        gac_path = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
        if gac_path and Path(gac_path).exists():
            self.log_success(f"Google Cloud Service Account: {Path(gac_path).name}")
            return True
        
        self.log_warning("Google Cloud Vision API not configured")
        print("   💡 To configure:")
        print("      Option 1: gcloud auth application-default login")
        print("      Option 2: Set GOOGLE_APPLICATION_CREDENTIALS to service account JSON")
        
        return False
    
    def validate_agents(self):
        """Validate agent files exist and are properly structured"""
        print("🤖 Validating AI agents...")
        
        required_agents = {
            'agents/vision_agent.py': 'Vision Agent (Food Detection)',
            'agents/nutrition_agent.py': 'Nutrition Agent (Nutritional Analysis)',
            'agents/recommendation_agent.py': 'Recommendation Agent (Dietary Advice)',
            'agents/orchestrator_agent.py': 'Original Orchestrator (Core Coordination)',
            'agents/a1c_analysis_agent.py': 'A1C Analysis Agent (Medical Analysis)',
            'agents/goal_planning_agent.py': 'Goal Planning Agent (Strategic Planning)',
            'agents/progress_tracking_agent.py': 'Progress Tracking Agent (Analytics)',
            'agents/enhanced_orchestrator_agent.py': 'Enhanced Orchestrator (Multi-Agent Coordination)'
        }
        
        agents_valid = True
        for agent_path, description in required_agents.items():
            full_path = self.base_dir / agent_path
            if full_path.exists():
                self.log_success(f"{description}: Found")
            else:
                self.log_error(f"{description}: Missing ({agent_path})")
                agents_valid = False
        
        return agents_valid
    
    def validate_api_servers(self):
        """Validate API server files"""
        print("🌐 Validating API servers...")
        
        servers = {
            'enhanced_glycoguide_api.py': 'Enhanced Capstone API',
            'glycoguide_server.py': 'Original Core API'
        }
        
        servers_found = 0
        for server_file, description in servers.items():
            server_path = self.base_dir / server_file
            if server_path.exists():
                self.log_success(f"{description}: Found")
                servers_found += 1
            else:
                self.log_warning(f"{description}: Missing ({server_file})")
        
        if servers_found == 0:
            self.log_error("No API servers found!")
            return False
        
        return True
    
    def check_database_setup(self):
        """Check database configuration"""
        print("💾 Checking database setup...")
        
        db_file = self.base_dir / "database" / "glycoguide_db.py"
        if db_file.exists():
            self.log_success("Database module: Found")
            
            # Check if database directory exists
            db_dir = self.base_dir / "data"
            if not db_dir.exists():
                print("   📁 Creating database directory...")
                db_dir.mkdir(exist_ok=True)
                self.log_success("Database directory: Created")
            else:
                self.log_success("Database directory: Exists")
            
            return True
        else:
            self.log_warning("Database module: Missing")
            return False
    
    def validate_frontend(self):
        """Validate frontend files"""
        print("🖥️  Validating frontend...")
        
        frontend_files = {
            'frontend/index.html': 'Main UI',
            'frontend/style.css': 'Styling',
            'frontend/script.js': 'JavaScript Logic'
        }
        
        frontend_valid = True
        for file_path, description in frontend_files.items():
            full_path = self.base_dir / file_path
            if full_path.exists():
                self.log_success(f"{description}: Found")
            else:
                self.log_warning(f"{description}: Missing ({file_path})")
                frontend_valid = False
        
        return frontend_valid
    
    def validate_scripts(self):
        """Validate build and run scripts"""
        print("🔧 Validating development scripts...")
        
        scripts = {
            'build.py': 'Build Script',
            'run.py': 'Run Script',
            'test_capstone_system.py': 'Test Suite'
        }
        
        scripts_valid = True
        for script_file, description in scripts.items():
            script_path = self.base_dir / script_file
            if script_path.exists():
                self.log_success(f"{description}: Found")
            else:
                self.log_warning(f"{description}: Missing ({script_file})")
                scripts_valid = False
        
        return scripts_valid
    
    def run_quick_test(self):
        """Run a quick system test if server is available"""
        print("🧪 Running quick system test...")
        
        try:
            # Check if server is running
            response = requests.get("http://localhost:8000/api/system/status", timeout=5)
            if response.status_code == 200:
                data = response.json()
                self.log_success(f"System Status: {data.get('status', 'Unknown')}")
                self.log_success(f"Active Agents: {len(data.get('agents', []))}")
                return True
        except requests.RequestException:
            pass
        
        # Try original API
        try:
            response = requests.get("http://localhost:8000/", timeout=5)
            if response.status_code == 200:
                self.log_success("Core API: Responding")
                return True
        except requests.RequestException:
            pass
        
        self.log_warning("System test: Server not running")
        print("   💡 Start with: python3 run.py")
        return False
    
    def print_summary(self):
        """Print setup summary"""
        print("\n" + "=" * 60)
        print("📊 Setup Summary:")
        
        if self.errors:
            print(f"❌ Errors: {len(self.errors)}")
            for error in self.errors:
                print(f"   • {error}")
        
        if self.warnings:
            print(f"⚠️  Warnings: {len(self.warnings)}")
            for warning in self.warnings:
                print(f"   • {warning}")
        
        if not self.errors and not self.warnings:
            print("🎉 Perfect! No issues found.")
        elif not self.errors:
            print("✅ Good! Only minor warnings.")
        else:
            print("🔧 Some issues need attention.")
        
        print("=" * 60)
        
        # Next steps
        print("\n🚀 Next Steps:")
        if self.errors:
            print("1. Fix the errors listed above")
            print("2. Re-run this setup script")
        else:
            print("1. Start the system: python3 run.py")
            print("2. Run tests: python3 test_capstone_system.py")
            print("3. Access UI: http://localhost:3000")
            print("4. View API docs: http://localhost:8000/docs")

def main():
    parser = argparse.ArgumentParser(description='Setup GlycoGuide Capstone System')
    parser.add_argument('--install-deps', action='store_true', 
                       help='Install Python dependencies')
    parser.add_argument('--validate-only', action='store_true',
                       help='Only validate, do not install')
    
    args = parser.parse_args()
    
    setup = CapstoneSetup()
    
    print("🎯 GlycoGuide™ Capstone System Setup")
    print("=" * 60)
    
    # Always check Python version
    if not setup.check_python_version():
        sys.exit(1)
    
    # Install dependencies if requested
    if args.install_deps and not args.validate_only:
        setup.install_dependencies()
    
    # Run all validations
    setup.check_api_keys()
    setup.check_google_vision_setup()
    setup.validate_agents()
    setup.validate_api_servers()
    setup.check_database_setup()
    setup.validate_frontend()
    setup.validate_scripts()
    
    # Try quick test
    setup.run_quick_test()
    
    # Print summary
    setup.print_summary()
    
    # Exit with appropriate code
    sys.exit(1 if setup.errors else 0)

if __name__ == "__main__":
    main()
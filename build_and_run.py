#!/usr/bin/env python3
"""
GlycoGuide™ Build and Run Script with API Validation
Comprehensive startup script that validates all LLM APIs before launch
"""

import os
import sys
import subprocess
import asyncio
import json
import time
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class GlycoGuideBuildRunner:
    """Build and run GlycoGuide with comprehensive API validation"""
    
    def __init__(self):
        self.start_time = time.time()
        self.validation_results = {}
        self.required_packages = [
            'fastapi',
            'uvicorn',
            'openai',
            'anthropic',
            'google-generativeai',
            'python-dotenv',
            'requests',
            'aiofiles',
            'python-multipart'
        ]
        
    def print_header(self):
        """Print startup header"""
        print("=" * 80)
        print("🚀 GlycoGuide™ Multi-Agent AI System - Build & Launch")
        print("=" * 80)
        print(f"📅 Build Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🏗️  Build Mode: Production-Ready Multi-LLM Validation")
        print("=" * 80)
        
    def check_python_environment(self):
        """Validate Python environment"""
        print("\n🐍 PYTHON ENVIRONMENT CHECK")
        print("-" * 40)
        
        python_version = sys.version_info
        print(f"Python Version: {python_version.major}.{python_version.minor}.{python_version.micro}")
        
        if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
            print("❌ Python 3.8+ required")
            return False
        else:
            print("✅ Python version compatible")
            return True
            
    def install_dependencies(self):
        """Install required packages"""
        print("\n📦 DEPENDENCY INSTALLATION")
        print("-" * 40)
        
        missing_packages = []
        for package in self.required_packages:
            try:
                __import__(package.replace('-', '_'))
                print(f"✅ {package} - already installed")
            except ImportError:
                missing_packages.append(package)
                print(f"❌ {package} - missing")
        
        if missing_packages:
            print(f"\n📥 Installing {len(missing_packages)} missing packages...")
            for package in missing_packages:
                try:
                    subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
                    print(f"✅ {package} - installed successfully")
                except subprocess.CalledProcessError as e:
                    print(f"❌ {package} - installation failed: {e}")
                    return False
        
        print("✅ All dependencies satisfied")
        return True
        
    def validate_api_keys(self):
        """Validate API key configuration"""
        print("\n🔑 API KEY VALIDATION")
        print("-" * 40)
        
        api_keys = {
            'OpenAI': os.getenv('OPENAI_API_KEY'),
            'Anthropic': os.getenv('ANTHROPIC_API_KEY'),
            'Gemini': os.getenv('GEMINI_API_KEY')
        }
        
        valid_keys = 0
        for provider, key in api_keys.items():
            if key and len(key) > 20:  # Basic validation
                print(f"✅ {provider} API Key: Configured ({len(key)} chars)")
                valid_keys += 1
            else:
                print(f"❌ {provider} API Key: Missing or invalid")
                
        self.validation_results['api_keys_configured'] = valid_keys
        return valid_keys >= 1  # At least one API key needed
        
    async def test_openai_api(self):
        """Test OpenAI API connection"""
        try:
            import openai
            client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
            
            # Test with a simple completion
            response = await asyncio.to_thread(
                client.chat.completions.create,
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": "Test connection - respond with 'OK'"}],
                max_tokens=10,
                temperature=0
            )
            
            if response.choices[0].message.content:
                print("✅ OpenAI API: Connection successful")
                return True
                
        except Exception as e:
            print(f"❌ OpenAI API: Connection failed - {str(e)[:100]}")
            return False
            
    async def test_anthropic_api(self):
        """Test Anthropic API connection"""
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
            
            # Test with a simple message
            response = await asyncio.to_thread(
                client.messages.create,
                model="claude-3-haiku-20240307",
                max_tokens=10,
                messages=[{"role": "user", "content": "Test connection - respond with 'OK'"}]
            )
            
            if response.content:
                print("✅ Anthropic API: Connection successful")
                return True
                
        except Exception as e:
            print(f"❌ Anthropic API: Connection failed - {str(e)[:100]}")
            return False
            
    async def test_gemini_api(self):
        """Test Google Gemini API connection"""
        try:
            import google.generativeai as genai
            
            api_key = os.getenv('GEMINI_API_KEY')
            if not api_key:
                print("❌ Gemini API: No API key configured")
                return False
                
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            # Test with a simple prompt
            response = await model.generate_content_async("Test connection - respond with 'OK'")
            
            if response.text:
                print("✅ Gemini API: Connection successful")
                return True
                
        except Exception as e:
            print(f"❌ Gemini API: Connection failed - {str(e)[:100]}")
            return False
            
    async def validate_llm_apis(self):
        """Validate all LLM API connections"""
        print("\n🤖 LLM API CONNECTION TESTS")
        print("-" * 40)
        
        # Test APIs in parallel
        api_tests = []
        
        if os.getenv('OPENAI_API_KEY'):
            api_tests.append(('openai', self.test_openai_api()))
            
        if os.getenv('ANTHROPIC_API_KEY'):
            api_tests.append(('anthropic', self.test_anthropic_api()))
            
        if os.getenv('GEMINI_API_KEY'):
            api_tests.append(('gemini', self.test_gemini_api()))
            
        if not api_tests:
            print("❌ No API keys configured - system will use mock responses")
            return False
            
        # Execute tests
        working_apis = 0
        for api_name, test_coro in api_tests:
            try:
                result = await test_coro
                if result:
                    working_apis += 1
                    self.validation_results[f'{api_name}_working'] = True
                else:
                    self.validation_results[f'{api_name}_working'] = False
            except Exception as e:
                print(f"❌ {api_name.title()} API: Test failed - {e}")
                self.validation_results[f'{api_name}_working'] = False
                
        self.validation_results['working_apis'] = working_apis
        
        if working_apis >= 2:
            print(f"🎉 Multi-LLM System Ready: {working_apis} APIs working")
            return True
        elif working_apis >= 1:
            print(f"🟡 Single LLM Mode: {working_apis} API working (others will use fallbacks)")
            return True
        else:
            print("❌ No LLM APIs working - check your API keys")
            return False
            
    def validate_file_structure(self):
        """Validate required files exist"""
        print("\n📁 FILE STRUCTURE VALIDATION")
        print("-" * 40)
        
        required_files = [
            'glycoguide_server.py',
            'agents/enhanced_orchestrator_agent.py',
            'agents/a1c_analysis_agent.py',
            'agents/goal_planning_agent.py',
            'agents/progress_tracking_agent.py',
            'config/llm_config.py',
            'database/glycoguide_db.py',
            'frontend/index.html'
        ]
        
        missing_files = []
        for file_path in required_files:
            if os.path.exists(file_path):
                print(f"✅ {file_path}")
            else:
                print(f"❌ {file_path} - missing")
                missing_files.append(file_path)
                
        if missing_files:
            print(f"\n❌ Missing {len(missing_files)} required files")
            return False
        else:
            print("✅ All required files present")
            return True
            
    def create_database(self):
        """Initialize database if needed"""
        print("\n🗄️ DATABASE INITIALIZATION")
        print("-" * 40)
        
        try:
            # Create data directory if it doesn't exist
            os.makedirs('data', exist_ok=True)
            
            # Import and initialize database
            sys.path.append(os.getcwd())
            from database.glycoguide_db import GlycoGuideDB
            
            db = GlycoGuideDB()
            print("✅ Database initialized successfully")
            return True
            
        except Exception as e:
            print(f"❌ Database initialization failed: {e}")
            return False
            
    def generate_validation_report(self):
        """Generate comprehensive validation report"""
        print("\n📊 SYSTEM VALIDATION REPORT")
        print("=" * 80)
        
        total_checks = 0
        passed_checks = 0
        
        # API Status
        working_apis = self.validation_results.get('working_apis', 0)
        configured_apis = self.validation_results.get('api_keys_configured', 0)
        
        print(f"🤖 LLM APIs: {working_apis} working / {configured_apis} configured")
        total_checks += 1
        if working_apis >= 1:
            passed_checks += 1
            
        # Individual API status
        for api in ['openai', 'anthropic', 'gemini']:
            status = self.validation_results.get(f'{api}_working', False)
            status_icon = "✅" if status else "❌"
            print(f"   {status_icon} {api.title()}: {'Working' if status else 'Failed'}")
            
        # System readiness
        print(f"\n🚀 System Status:")
        if working_apis >= 2:
            print("   🎉 MULTI-LLM MODE: Full capstone demonstration ready")
        elif working_apis >= 1:
            print("   🟡 SINGLE-LLM MODE: Basic functionality with fallbacks")
        else:
            print("   ❌ MOCK MODE: No APIs working, using mock responses")
            
        success_rate = (passed_checks / total_checks) * 100 if total_checks > 0 else 0
        print(f"\n📈 Validation Success Rate: {success_rate:.0f}%")
        
        elapsed_time = time.time() - self.start_time
        print(f"⏱️  Total Build Time: {elapsed_time:.2f} seconds")
        
        return success_rate >= 50  # 50% success rate minimum
        
    async def start_server(self):
        """Start the GlycoGuide server"""
        print("\n🌟 STARTING GLYCOGUIDE SERVER")
        print("=" * 80)
        
        try:
            # Import the server
            sys.path.append(os.getcwd())
            
            print("🔧 Loading server configuration...")
            print("🚀 Starting FastAPI server...")
            print("🌐 Server will be available at: http://127.0.0.1:8080")
            print("📱 Frontend dashboard: http://127.0.0.1:8080")
            print("📚 API documentation: http://127.0.0.1:8080/docs")
            print("\n💡 Press Ctrl+C to stop the server")
            print("=" * 80)
            
            # Start the server
            os.execv(sys.executable, [sys.executable, 'glycoguide_server.py'])
            
        except Exception as e:
            print(f"❌ Server startup failed: {e}")
            return False
            
    async def run_build_process(self):
        """Execute complete build and validation process"""
        self.print_header()
        
        # Step 1: Python Environment
        if not self.check_python_environment():
            print("❌ Build failed: Python environment incompatible")
            return False
            
        # Step 2: Dependencies
        if not self.install_dependencies():
            print("❌ Build failed: Dependency installation failed")
            return False
            
        # Step 3: API Keys
        if not self.validate_api_keys():
            print("⚠️  Warning: No API keys configured - system will use mock responses")
            
        # Step 4: File Structure
        if not self.validate_file_structure():
            print("❌ Build failed: Missing required files")
            return False
            
        # Step 5: Database
        if not self.create_database():
            print("❌ Build failed: Database initialization failed")
            return False
            
        # Step 6: LLM API Tests
        await self.validate_llm_apis()
        
        # Step 7: Generate Report
        build_success = self.generate_validation_report()
        
        if build_success:
            print("\n🎉 BUILD SUCCESSFUL - Starting GlycoGuide™ Server...")
            await self.start_server()
        else:
            print("\n❌ BUILD FAILED - Please fix the issues above before starting")
            return False

def main():
    """Main entry point"""
    try:
        builder = GlycoGuideBuildRunner()
        asyncio.run(builder.run_build_process())
    except KeyboardInterrupt:
        print("\n\n🛑 Build process interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Build process failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
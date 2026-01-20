#!/usr/bin/env python3
"""
GlycoGuide™ Credential Checker
=============================
This script shows exactly which Google Cloud credentials are being used
"""

import os
import sys
from pathlib import Path

def check_environment_variables():
    """Check environment variables related to Google credentials"""
    print("🔍 Environment Variables:")
    print("-" * 50)
    
    # Check GOOGLE_APPLICATION_CREDENTIALS
    gac = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
    if gac:
        print(f"✅ GOOGLE_APPLICATION_CREDENTIALS: {gac}")
        if os.path.exists(gac):
            print(f"   📄 File exists: {os.path.getsize(gac)} bytes")
        else:
            print(f"   ❌ File does not exist!")
    else:
        print("ℹ️  GOOGLE_APPLICATION_CREDENTIALS: Not set (using Application Default Credentials)")
    
    # Check other relevant env vars
    other_vars = ['GOOGLE_CLOUD_PROJECT', 'GCLOUD_PROJECT', 'GCP_PROJECT']
    for var in other_vars:
        value = os.environ.get(var)
        if value:
            print(f"✅ {var}: {value}")

def check_application_default_credentials():
    """Check Application Default Credentials"""
    print("\n🔑 Application Default Credentials:")
    print("-" * 50)
    
    try:
        from google.auth import default
        from google.auth.exceptions import DefaultCredentialsError
        
        credentials, project = default()
        print(f"✅ Credentials found!")
        print(f"   📧 Type: {type(credentials).__name__}")
        if hasattr(credentials, 'service_account_email'):
            print(f"   📧 Service Account: {credentials.service_account_email}")
        if project:
            print(f"   🏗️  Project: {project}")
        
        # Check if credentials are valid
        credentials.refresh(Request())
        print(f"   ✅ Credentials are valid and refreshed")
        
    except DefaultCredentialsError as e:
        print(f"❌ No Application Default Credentials found: {e}")
    except Exception as e:
        print(f"⚠️  Error checking credentials: {e}")

def check_vision_agent_credentials():
    """Check what the Vision Agent is actually using"""
    print("\n👁️ Vision Agent Credentials:")
    print("-" * 50)
    
    try:
        # Add the project directory to path
        project_dir = Path(__file__).parent
        sys.path.insert(0, str(project_dir))
        
        from agents.vision_agent import VisionAgent
        
        agent = VisionAgent()
        print(f"✅ Vision Agent initialized")
        print(f"   🤖 Using Google Vision: {agent.use_google_vision}")
        
        if agent.use_google_vision and hasattr(agent, 'vision_client'):
            print(f"   📡 Vision Client: {type(agent.vision_client).__name__}")
            
            # Try to get project info from client
            try:
                # This will show what project the client is using
                project_path = agent.vision_client.common_project_path("test")
                print(f"   🏗️  Client Project Path: {project_path}")
            except Exception as e:
                print(f"   ℹ️  Could not determine project from client: {e}")
    
    except Exception as e:
        print(f"❌ Error initializing Vision Agent: {e}")

def check_gcloud_config():
    """Check gcloud configuration"""
    print("\n⚙️ gcloud Configuration:")
    print("-" * 50)
    
    try:
        import subprocess
        
        # Get active account
        result = subprocess.run(
            ['gcloud', 'auth', 'list', '--filter=status:ACTIVE', '--format=value(account)'],
            capture_output=True, text=True
        )
        if result.returncode == 0 and result.stdout.strip():
            print(f"✅ Active Account: {result.stdout.strip()}")
        
        # Get current project
        result = subprocess.run(
            ['gcloud', 'config', 'get-value', 'project'],
            capture_output=True, text=True
        )
        if result.returncode == 0 and result.stdout.strip():
            print(f"✅ Current Project: {result.stdout.strip()}")
        
        # Check if ADC is configured
        result = subprocess.run(
            ['gcloud', 'auth', 'application-default', 'print-access-token'],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            print(f"✅ Application Default Credentials: Configured")
        else:
            print(f"❌ Application Default Credentials: Not configured")
            
    except Exception as e:
        print(f"❌ Error checking gcloud: {e}")

def main():
    """Main function"""
    print("=" * 60)
    print("🍽️  GlycoGuide™ Credential Analysis")
    print("=" * 60)
    
    check_environment_variables()
    check_gcloud_config()
    check_application_default_credentials()
    check_vision_agent_credentials()
    
    print("\n" + "=" * 60)
    print("📋 Summary:")
    print("   🔍 This shows exactly which credentials your app is using")
    print("   🎯 Application Default Credentials (ADC) are preferred")
    print("   📄 JSON files override ADC when GOOGLE_APPLICATION_CREDENTIALS is set")
    print("=" * 60)

if __name__ == "__main__":
    main()
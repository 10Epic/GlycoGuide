#!/bin/bash

# GlycoGuide™ - Google Cloud Vision API Setup (Alternative Methods)
# For users who can't download JSON service account keys due to policy restrictions

echo "🚀 GlycoGuide™ - Alternative Google Vision API Setup"
echo "=================================================="
echo ""

echo "🔍 Checking available authentication methods..."
echo ""

# Check if gcloud is installed
if command -v gcloud &> /dev/null; then
    echo "✅ Google Cloud CLI (gcloud) is installed"
    
    # Check if user is authenticated
    ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>/dev/null | head -1)
    if [ -n "$ACCOUNT" ]; then
        echo "✅ Currently authenticated as: $ACCOUNT"
        
        # Check current project
        PROJECT=$(gcloud config get-value project 2>/dev/null)
        if [ -n "$PROJECT" ]; then
            echo "✅ Current project: $PROJECT"
        else
            echo "⚠️  No project set. Use: gcloud config set project YOUR_PROJECT_ID"
        fi
        
        echo ""
        echo "🎯 Setting up Application Default Credentials..."
        echo "Run this command to enable Vision API access:"
        echo ""
        echo "   gcloud auth application-default login"
        echo ""
        
        # Test current credentials
        echo "🧪 Testing current authentication..."
        cd /Users/jagannathmishra/GLYCOGUIDE
        source .venv/bin/activate
        
        python3 << 'EOF'
import os
os.environ.pop('GOOGLE_APPLICATION_CREDENTIALS', None)  # Remove explicit credentials

try:
    from agents.vision_agent import VisionAgent
    
    print("Testing with Application Default Credentials...")
    agent = VisionAgent()
    
    if agent.use_google_vision:
        print("🎉 SUCCESS! Google Cloud Vision API is working with your current authentication!")
    else:
        print("❌ Google Vision API not accessible with current authentication")
        print("   Run: gcloud auth application-default login")
        
except Exception as e:
    print(f"❌ Error: {e}")
    print("   You may need to run: gcloud auth application-default login")
EOF
        
    else
        echo "❌ Not authenticated with gcloud"
        echo ""
        echo "🔧 To authenticate:"
        echo "1. Run: gcloud auth login"
        echo "2. Run: gcloud config set project YOUR_PROJECT_ID"
        echo "3. Run: gcloud auth application-default login"
    fi
else
    echo "❌ Google Cloud CLI (gcloud) not found"
    echo ""
    echo "🔧 Install Google Cloud CLI:"
    echo "   https://cloud.google.com/sdk/docs/install"
fi

echo ""
echo "📋 Alternative Methods Summary:"
echo "1. ✅ Application Default Credentials (gcloud auth application-default login)"
echo "2. 📱 Google Cloud Shell (automatic authentication)"
echo "3. 🖥️  Google Compute Engine (automatic authentication)"
echo "4. 🔑 Service Account JSON (requires download permissions)"
echo ""

echo "📚 Documentation:"
echo "   https://cloud.google.com/docs/authentication/getting-started"
echo ""
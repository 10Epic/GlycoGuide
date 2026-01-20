#!/bin/bash

# GlycoGuide™ - Google Cloud Vision API Setup Script
# This script helps you configure Google Vision API credentials

echo "🚀 GlycoGuide™ - Google Cloud Vision API Setup"
echo "============================================="
echo ""

# Check if credentials directory exists
CREDS_DIR="/Users/jagannathmishra/GLYCOGUIDE/credentials"
if [ ! -d "$CREDS_DIR" ]; then
    echo "📁 Creating credentials directory..."
    mkdir -p "$CREDS_DIR"
    echo "✅ Created: $CREDS_DIR"
fi

echo ""
echo "📋 Next Steps:"
echo "1. Download your Google Cloud Vision API JSON key file"
echo "2. Save it as: $CREDS_DIR/google-vision-key.json"
echo "3. Run this command to set environment variable:"
echo ""
echo "   export GOOGLE_APPLICATION_CREDENTIALS=\"$CREDS_DIR/google-vision-key.json\""
echo ""
echo "4. Add this line to your ~/.bash_profile or ~/.zshrc for persistence:"
echo "   echo 'export GOOGLE_APPLICATION_CREDENTIALS=\"$CREDS_DIR/google-vision-key.json\"' >> ~/.bash_profile"
echo ""

# Check if credentials file exists
CREDS_FILE="$CREDS_DIR/google-vision-key.json"
if [ -f "$CREDS_FILE" ]; then
    echo "✅ Credentials file found: $CREDS_FILE"
    
    # Test the credentials
    echo "🧪 Testing Google Vision API access..."
    cd /Users/jagannathmishra/GLYCOGUIDE
    source .venv/bin/activate
    
    export GOOGLE_APPLICATION_CREDENTIALS="$CREDS_FILE"
    
    python -c "
import os
from agents.vision_agent import VisionAgent

print('Testing with credentials...')
agent = VisionAgent()
print(f'Google Vision Available: {agent.use_google_vision}')
if agent.use_google_vision:
    print('✅ Google Cloud Vision API is working!')
else:
    print('❌ Google Cloud Vision API setup failed')
    print('Check your credentials file and project permissions')
"
else
    echo "⚠️  Credentials file not found: $CREDS_FILE"
    echo "   Please download your JSON key file and save it there"
fi

echo ""
echo "📚 For detailed setup instructions, see:"
echo "   https://cloud.google.com/vision/docs/setup"
echo ""
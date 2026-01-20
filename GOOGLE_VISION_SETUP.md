# Google Cloud Vision API Setup Guide for GlycoGuide™

## 🎯 **Quick Setup Checklist**

### **Step 1: Google Cloud Console Setup**
1. **Go to**: https://console.cloud.google.com
2. **Create Project**: 
   - Click "Select a project" → "New Project"
   - Name: `glycoguide-vision`
   - Click "Create"

3. **Enable Vision API**:
   - Go to "APIs & Services" → "Library"
   - Search: "Cloud Vision API"
   - Click on it and press "Enable"

### **Step 2: Create Service Account**
1. **Navigate**: "IAM & Admin" → "Service Accounts"
2. **Create**: Click "+ CREATE SERVICE ACCOUNT"
3. **Details**:
   - Name: `glycoguide-vision-sa`
   - Description: `Service account for GlycoGuide food detection`
   - Click "Create and Continue"

4. **Grant Roles**:
   - Add role: "Cloud Vision AI Service Agent"
   - Click "Continue" → "Done"

### **Step 3: Generate & Download Key**
1. **Find your service account** in the list
2. **Click on it** → Go to "Keys" tab
3. **Add Key**: "Create new key" → "JSON"
4. **Download** the JSON file to your computer

### **Step 4: Install Credentials**
```bash
# 1. Save the downloaded JSON file as:
/Users/jagannathmishra/GLYCOGUIDE/credentials/google-vision-key.json

# 2. Set environment variable (run this in terminal):
export GOOGLE_APPLICATION_CREDENTIALS="/Users/jagannathmishra/GLYCOGUIDE/credentials/google-vision-key.json"

# 3. Make it permanent (add to your shell profile):
echo 'export GOOGLE_APPLICATION_CREDENTIALS="/Users/jagannathmishra/GLYCOGUIDE/credentials/google-vision-key.json"' >> ~/.bash_profile

# 4. Reload your shell:
source ~/.bash_profile
```

### **Step 5: Test the Setup**
```bash
# Run the test script:
cd /Users/jagannathmishra/GLYCOGUIDE
./test_google_vision.sh
```

## 🚨 **Common Issues & Solutions**

### **Issue 1: "Permission Denied"**
- **Solution**: Make sure your service account has "Cloud Vision AI Service Agent" role

### **Issue 2: "Billing not enabled"**
- **Solution**: Enable billing for your Google Cloud project (Vision API has free tier)

### **Issue 3: "File not found"**
- **Solution**: Check the path to your JSON file is correct

## 💡 **Free Tier Information**
- **First 1,000 requests/month**: FREE
- **Perfect for**: Development and testing
- **Pricing**: https://cloud.google.com/vision/pricing

## 🔧 **Alternative: Environment Variable**
If you prefer, you can set the environment variable directly:
```bash
# Option A: Temporary (this session only)
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/downloaded/key.json"

# Option B: Permanent (add to ~/.bash_profile or ~/.zshrc)
echo 'export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/key.json"' >> ~/.bash_profile
```
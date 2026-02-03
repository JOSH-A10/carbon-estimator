# Authentication Setup Guide

## 🔐 Step-by-Step Authentication Instructions

### 1. Google Earth Engine (GEE) Authentication

#### **Option A: Using Command Line (Recommended)**

Open PowerShell in this directory and run:

```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Authenticate GEE
earthengine authenticate
```

This will:
1. Open a browser window
2. Ask you to sign in with your Google account
3. Show an authorization code
4. Paste the code back in the terminal

#### **Option B: Using Python Script**

```powershell
.\.venv\Scripts\python.exe -c "import ee; ee.Authenticate()"
```

#### **Option C: Set Project ID**

If you get a "no project found" error, you need to set a project:

1. Go to: https://code.earthengine.google.com/
2. Sign up/Sign in with your Google account
3. Register a new project or use existing one
4. Note your project ID (e.g., "my-project-12345")

Then authenticate with project:

```python
import ee
ee.Authenticate()
ee.Initialize(project='your-project-id')
```

Or set environment variable:

```powershell
# PowerShell
$env:EARTHENGINE_PROJECT='your-project-id'

# Or permanently in System Environment Variables
# Add: EARTHENGINE_PROJECT = your-project-id
```

#### **Verify GEE Authentication**

```powershell
.\.venv\Scripts\python.exe -c "import ee; ee.Initialize(project='your-project-id'); print('GEE OK')"
```

---

### 2. Planet Labs Authentication

#### **Step 1: Get API Key**

1. Go to: https://www.planet.com/account/
2. Sign in or create account (free trial available)
3. Navigate to **My Settings** → **API Keys**
4. Copy your API key (starts with "PLAK...")

#### **Step 2: Set API Key**

**Option A: Environment Variable (Current Session)**

```powershell
# PowerShell
$env:PL_API_KEY='your-api-key-here'
```

**Option B: Permanent Environment Variable**

1. Search "Environment Variables" in Windows Start Menu
2. Click "Edit system environment variables"
3. Click "Environment Variables" button
4. Under "User variables" or "System variables", click "New"
5. Variable name: `PL_API_KEY`
6. Variable value: Your API key
7. Click OK

**Option C: Using .env file**

Create a file named `.env` in the project root:

```
PL_API_KEY=your-api-key-here
```

**Option D: Using Planet CLI**

```powershell
.\.venv\Scripts\planet.exe auth init --email your@email.com --password your-password
```

Or with API key directly:

```powershell
.\.venv\Scripts\planet.exe auth init --key your-api-key
```

#### **Verify Planet Authentication**

```powershell
.\.venv\Scripts\python.exe -c "from planet import Auth; auth = Auth.from_env(); print('Planet OK' if auth else 'No key')"
```

---

### 3. Quick Authentication Commands

Copy and paste these commands in PowerShell:

```powershell
# Activate environment
.\.venv\Scripts\Activate.ps1

# Authenticate GEE (will open browser)
earthengine authenticate

# Set Planet API key (replace with your key)
$env:PL_API_KEY='PLAK-your-api-key-here'

# Verify both
python -c "import ee; ee.Initialize(project='your-project-id'); print('✓ GEE OK')"
python -c "from planet import Auth; print('✓ Planet OK' if Auth.from_env() else '✗ No Planet key')"
```

---

### 4. Test Authentication Script

Run this to verify everything is working:

```powershell
.\.venv\Scripts\python.exe scripts/test_authentication.py
```

---

### 5. Common Issues

#### Issue: "no project found" (GEE)
**Solution**: Set `EARTHENGINE_PROJECT` environment variable or initialize with project ID

#### Issue: "API key cannot be empty" (Planet)
**Solution**: Set `PL_API_KEY` environment variable

#### Issue: "Not authenticated" after setting env var
**Solution**: Restart terminal/PowerShell to reload environment variables

#### Issue: GEE authentication times out
**Solution**: 
1. Check firewall settings
2. Try: `earthengine authenticate --authorization-code=...` with code from browser

---

### 6. Next Steps After Authentication

Once authenticated, you can:

1. **Test GEE data access**: Run `gee/01_extract_sentinel2.js` in GEE Code Editor
2. **Test Python modules**: `python -c "from src.config import *; validate_configuration()"`
3. **Run pipeline**: `python scripts/run_pipeline.py --help`

---

### 📝 Notes

- **GEE**: Free for research and non-commercial use
- **Planet**: Free trial available, or requires subscription for production use
- **Authentication persists**: Once set up, you don't need to re-authenticate unless credentials expire
- **Security**: Never commit API keys to Git! Add `.env` to `.gitignore`

---

### 🆘 Getting Help

If authentication fails:

1. Check GEE status: https://status.earthengine.google.com/
2. Check Planet status: https://status.planet.com/
3. GEE documentation: https://developers.google.com/earth-engine/guides/auth
4. Planet documentation: https://developers.planet.com/docs/apis/
5. Open issue on project repository with error message

---

## ✅ Success Indicators

You should see:

```
✓ GEE: Successfully queried Sentinel-2 image
✓ Planet: Authentication verified
✓ All authentication complete!
```

Once you see this, you're ready to run the carbon estimation pipeline!

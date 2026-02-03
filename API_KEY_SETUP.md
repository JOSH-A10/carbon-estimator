# API Key Configuration Guide

## Quick Setup

Store your Planet Labs API key permanently so you don't have to enter it every time:

```bash
python scripts/setup_planet_key.py
```

Or provide it directly:

```bash
python scripts/setup_planet_key.py YOUR_PLANET_API_KEY_HERE
```

## What This Does

- Stores your Planet API key in `.env` file
- `.env` is in `.gitignore` so it won't be committed to Git
- All scripts automatically load from `.env` on startup
- No need to set environment variables manually anymore

## Get Your Planet API Key

1. Go to: https://www.planet.com/account/#/user-settings
2. Sign in (or create a free account)
3. Copy your API key from "My Settings" → "API Keys"

## After Setup

Just run scripts normally:

```bash
# Download Planet imagery (no need to set PL_API_KEY)
python scripts/download_planet_data.py --aoi data/raw/FUSED_AOI_2023_2024.tif

# Download GEE data (uses existing authentication)
python scripts/download_gee_data.py --aoi data/raw/FUSED_AOI_2023_2024.tif
```

## Manual Configuration

If you prefer, edit `.env` file directly:

```bash
# Open in editor
notepad .env

# Or use PowerShell
"`$env:PL_API_KEY='your_key_here'" | Out-File -FilePath .env -Encoding utf8
```

## File Structure

```
carbon-estimator/
├── .env                    # Your API keys (DO NOT COMMIT)
├── .env.template           # Template file (can commit)
└── scripts/
    ├── setup_planet_key.py # Setup helper
    └── download_*.py       # Auto-loads .env
```

## Troubleshooting

**"API key not found" error:**
```bash
# Check if .env exists
cat .env

# Re-run setup
python scripts/setup_planet_key.py
```

**"Invalid API key" error:**
- Verify your key at: https://www.planet.com/account/#/user-settings
- Make sure there are no spaces or quotes around the key in `.env`
- Should look like: `PL_API_KEY=PLAKxxxxxxxxxxxxxxxxxxxxx`

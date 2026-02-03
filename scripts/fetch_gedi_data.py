"""
⚠️  DEPRECATED - Use scripts/gedi_l4a_authoritative.py instead ⚠️

This script fetched GEDI L2A height data for ML training, which is INCORRECT.

WHY DEPRECATED:
- GEDI L2A (height) was used to TRAIN Random Forest models
- This violates the principle of using authoritative data directly
- GEDI L4A (biomass) is the correct product for carbon accounting
- GEDI L4A is already calibrated with FIA plots - no ML needed

✅ CORRECT USAGE:
Use scripts/gedi_l4a_authoritative.py to fetch GEDI L4A biomass directly.

Example:
  python scripts/gedi_l4a_authoritative.py \
    --bbox -84.0 10.0 -83.5 10.5 \
    --start-date 2019-04-01 \
    --end-date 2023-12-31 \
    --output gedi_l4a_biomass.geojson \
    --forest-area 412.6

DATE DEPRECATED: February 1, 2026
SEE: scripts/gedi_l4a_authoritative.py
"""

raise ImportError(
    "❌ fetch_gedi_data.py is DEPRECATED.\n\n"
    "This script incorrectly fetched GEDI L2A height for ML training.\n"
    "GEDI L4A provides AUTHORITATIVE biomass - use it directly.\n\n"
    "✅ NEW: Use scripts/gedi_l4a_authoritative.py\n"
    "Example:\n"
    "  python scripts/gedi_l4a_authoritative.py --bbox W S E N --output gedi.geojson\n"
)

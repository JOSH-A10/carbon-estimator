# Quick Start: USA Forest Carbon Estimation

**New authoritative workflow using GEDI L4A (FIA-calibrated biomass)**

---

## 🚀 Quick Start (3 Steps)

### Step 1: Fetch GEDI L4A Biomass
```bash
python scripts/gedi_l4a_authoritative.py \
  --bbox -84.0 10.0 -83.5 10.5 \
  --start-date 2019-04-01 \
  --end-date 2023-12-31 \
  --output data/processed/gedi_l4a_biomass.geojson
```

**What it does:**
- Fetches GEDI L4A footprints (authoritative biomass, FIA-calibrated)
- Applies quality filters (quality_flag == 1, degrade_flag == 0)
- Saves GeoJSON with AGBD (Mg/ha) and uncertainty

**Output:**
```json
{
  "agbd_Mg_ha": [147.3, 152.1, 139.8, ...],
  "agbd_se_Mg_ha": [18.4, 19.2, 17.5, ...],
  "lat": [...],
  "lon": [...]
}
```

---

### Step 2: Create Forest Mask
```bash
# Option A: From NLCD (recommended for USA)
python scripts/create_forest_mask_from_nlcd.py \
  --bbox -84.0 10.0 -83.5 10.5 \
  --output data/processed/forest_mask.tif

# Option B: From Sentinel-2 NDVI (if NLCD unavailable)
python scripts/sentinel2_qa_features.py \
  --sentinel2 data/raw/sentinel2_composite.tif \
  --output data/processed/forest_mask.tif \
  --ndvi-threshold 0.4
```

**What it does:**
- Creates binary mask (1 = forest, 0 = non-forest)
- NLCD uses classes 41 (Deciduous), 42 (Evergreen), 43 (Mixed)
- Calculates forest area (ha)

---

### Step 3: Calculate Carbon
```bash
python scripts/usa_forest_carbon_estimation.py \
  --gedi-geojson data/processed/gedi_l4a_biomass.geojson \
  --forest-mask data/processed/forest_mask.tif \
  --output results/carbon_summary.json
```

**What it does:**
- Aggregates GEDI L4A biomass to AOI
- Applies IPCC carbon factors (C = AGB × 0.47, CO₂e = C × 3.67)
- Propagates uncertainty
- Saves carbon summary

**Output:**
```json
{
  "forest_area_ha": 412.6,
  "biomass": {
    "mean_agbd_Mg_ha": 147.3,
    "total_agb_Mg": 60762.0
  },
  "carbon": {
    "total_carbon_Mg": 28558.1
  },
  "co2e": {
    "total_co2e_Mg": 104807.2,
    "uncertainty_pct": 14.9
  },
  "data_source": {
    "product": "GEDI L4A",
    "authoritative": true,
    "method": "Direct biomass - NO ML prediction"
  }
}
```

---

## ✅ That's It!

**No ML training, no height prediction, no species assumptions.**

---

## 📊 What You Get

| Metric | Value | Unit |
|--------|-------|------|
| Forest Area | 412.6 | ha |
| Mean AGBD | 147.3 ± 18.4 | Mg/ha |
| Total AGB | 60,762 | Mg |
| Total Carbon | 28,558 | Mg C |
| Total CO₂e | 104,807 ± 15,616 | Mg CO₂e |
| **Uncertainty** | **±14.9%** | - |

**Suitable for USFS/EPA carbon accounting** ✅

---

## ❌ Common Mistakes to Avoid

### DON'T Use Old Scripts
```bash
# ❌ WRONG (deprecated)
python scripts/fetch_gedi_data.py --aoi ...
python scripts/plantation_carbon_estimation.py --species teak ...

# ✅ CORRECT
python scripts/gedi_l4a_authoritative.py --bbox ...
python scripts/usa_forest_carbon_estimation.py --gedi-geojson ...
```

### DON'T Train ML Models on GEDI
```python
# ❌ WRONG
from src.gedi_calibration import GEDIHeightCalibrator
calibrator.calibrate(sentinel2, sentinel1, gedi)

# ✅ CORRECT
from scripts.gedi_l4a_authoritative import fetch_gedi_l4a_biomass
result = fetch_gedi_l4a_biomass(aoi_bbox)
# Use result['statistics']['mean_agbd_Mg_ha'] directly
```

### DON'T Predict Height or Biomass
```python
# ❌ WRONG
height = predict_height_from_sar(sentinel1)
biomass = allometric_equation(height, wood_density)

# ✅ CORRECT
# GEDI L4A already provides biomass - use it directly
biomass = gedi_result['statistics']['mean_agbd_Mg_ha']
```

---

## 🆘 Troubleshooting

### No GEDI Data Found
```
No GEDI L4A footprints found
```

**Solutions:**
1. Expand date range to full GEDI mission (2019-04-01 to 2023-12-31)
2. Increase AOI size (GEDI ~25m footprints, needs larger area)
3. Use FIA plots instead: https://apps.fs.usda.gov/fia/datamart/

### High Uncertainty (>25%)
```
Uncertainty: ±35%
```

**Solutions:**
1. Get more GEDI footprints (expand AOI or date range)
2. Improve forest mask (use NLCD instead of NDVI)
3. Stratify by forest type
4. Add FIA plots for validation

### Import Errors
```python
ImportError: gedi_calibration module is DEPRECATED
```

**Solution:**
```python
# Update imports
from scripts.gedi_l4a_authoritative import (
    fetch_gedi_l4a_biomass,
    calculate_carbon_from_gedi_l4a
)
```

---

## 📚 Learn More

- **Full Documentation:** `GEDI_USAGE_REFACTORING.md`
- **Usage Restrictions:** `SENTINEL_USAGE_RESTRICTIONS.md`
- **API Reference:** `docs/API_REFERENCE.md`
- **FAQ:** `docs/FAQ.md`

---

**Ready to get started? Run the 3 commands above!** 🚀

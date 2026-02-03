# Sentinel-1 and Sentinel-2 Usage Restrictions
## USA GEDI/FIA-Calibrated Forest Carbon Workflows

**Last Updated:** February 1, 2026  
**Project:** Carbon Estimator - USA Forest Analysis

---

## 🚨 Critical Policy Changes

This codebase has been refactored to comply with USFS/ESA remote sensing standards for USA-based forest carbon analysis. Optical and SAR satellite data are **restricted to supporting roles only** and cannot be used for direct biomass/height estimation without ground truth calibration.

---

## 📡 Sentinel-2 Usage Restrictions

### ✅ ALLOWED Uses
- **Forest mask validation** (binary presence/absence QA)
- **Visualization** (RGB composites, false color)
- **Change detection** (NDVI/NDMI time series)
- **Phenology monitoring** (seasonal greenness)

### ❌ PROHIBITED Uses
- Biomass estimation
- Canopy height modeling
- Canopy cover % inference
- Forest structure classification
- Direct carbon accounting
- ML features for biomass/height models (without GEDI/FIA calibration)

### 📊 Restricted Export Bands
**GEE Script:** `gee/01_extract_sentinel2.js`

**Bands Exported:** 5 only (reduced from 13)
- B2 (Blue)
- B3 (Green)
- B4 (Red)
- B8 (NIR)
- B11 (SWIR1)

**Indices Exported:** 3 only (reduced from 7)
- NDVI (Normalized Difference Vegetation Index)
- EVI (Enhanced Vegetation Index)
- NDMI (Normalized Difference Moisture Index)

**Removed:**
- SAVI, FAPAR, NDRE, GNDVI, MSI, NDWI
- NDVI texture metrics
- Canopy cover % estimation
- Density classification (sparse/medium/dense)

### 🛡️ Enforcement Mechanisms
1. **Python Module:** `scripts/sentinel2_qa_features.py`
   - `Sentinel2UsageError` exception class
   - `guard_against_misuse()` runtime checks
   - All outputs tagged with `supporting_data_only=True`

2. **Metadata Tags:**
   ```json
   {
     "usage_scope": "QA_VISUALIZATION_ONLY",
     "allowed_for": ["forest_mask_validation", "visualization", "change_detection"],
     "NOT_allowed_for": ["biomass_estimation", "height_modeling", "canopy_structure", "carbon_accounting"]
   }
   ```

### 📖 Rationale
**Scientific Basis:** Sentinel-2 (10m optical) physically cannot resolve canopy structure. Spectral reflectance correlates weakly with biomass in dense forests (R² < 0.3) and saturates at ~100 Mg/ha. For defensible carbon accounting, use GEDI L2A (1m vertical accuracy) or FIA ground plots.

**References:**
- Zhu et al. (2016): "Optical saturation in dense forests"
- Puliti et al. (2017): "Lidar vs. optical for biomass"
- USFS FIA Protocol: Ground truth required for carbon accounting

---

## 📡 Sentinel-1 Usage Restrictions

### ✅ ALLOWED Uses
- **Disturbance detection** (backscatter change flags)
- **Temporal consistency QA** (sudden drops indicate deforestation)
- **Binary change flags** (yes/no disturbance detected)

### ❌ PROHIBITED Uses
- Biomass estimation
- Canopy height estimation
- Forest structure inference
- Carbon loss quantification
- ML features for biomass models
- Any structural metric derivation

### 📊 Restricted Export Bands
**GEE Script:** `gee/02_extract_sentinel1.js`

**Bands Exported:** 2 only (reduced from 10)
- VV (dB) - Backscatter vertical transmit/receive
- VH (dB) - Backscatter vertical/horizontal cross-pol

**Removed:**
- VV/VH ratio
- VH/VV ratio  
- RVI (Radar Vegetation Index)
- All GLCM texture metrics (entropy, contrast, variance)
- Temporal standard deviation (for biomass proxy)

### 🛡️ Enforcement Mechanisms
1. **Python Module:** `scripts/sentinel1_disturbance_only.py`
   - `Sentinel1UsageError` exception class
   - `guard_against_biomass_misuse()` runtime checks
   - `detect_disturbance_simple()` - binary flag only

2. **Feature Stack Guard:** `src/feature_stack.py`
   - Raises `ValueError` if prohibited features requested
   - Blocked features: `VV_VH_ratio`, `VH_VV_ratio`, `RVI`, `VV_VH_diff`

3. **Metadata Tags:**
   ```json
   {
     "usage_scope": "SUPPORTING_DATA_ONLY",
     "allowed_for": ["disturbance_detection", "temporal_consistency_qa", "change_flags"],
     "NOT_allowed_for": ["biomass_estimation", "height_estimation", "canopy_structure", "carbon_accounting", "ml_features"],
     "rationale": "SAR backscatter is not a reliable estimator of biomass or canopy height without field calibration (USFS/ESA standards)"
   }
   ```

### 📖 Rationale
**Scientific Basis:** Sentinel-1 C-band SAR backscatter saturates at ~100 Mg/ha in forests and is highly sensitive to moisture, incidence angle, and phenology. Height estimation requires PolInSAR or tomography (not available in GRD). Biomass models require extensive field calibration (R² = 0.2-0.6 typical).

**References:**
- Santoro et al. (2015): "SAR biomass saturation"
- Askne et al. (2017): "C-band limitations for forest structure"
- ESA Biomass CCI: Field calibration required

---

## 🌲 What TO Use for Structural Metrics

### GEDI L2A (LiDAR)
**Use for:**
- Canopy height (RH98, RH50)
- Fractional canopy cover
- Vertical structure profile
- Forest vs. non-forest classification

**Module:** `scripts/fetch_gedi_data.py`  
**Calibration:** `src/gedi_calibration.py` (Random Forest with GEDI ground truth)

### FIA Plots (USFS)
**Use for:**
- Ground-truth biomass (Mg/ha)
- Tree species composition
- DBH distributions
- Stand density (trees/ha)

**Data Source:** USFS FIA DataMart (https://apps.fs.usda.gov/fia/datamart/)  
**Spatial Join:** Match FIA plots to satellite pixels

---

## 📝 Modified Files Summary

### Google Earth Engine Scripts
1. ✅ `gee/01_extract_sentinel2.js` - Restricted to NDVI/EVI/NDMI only
2. ✅ `gee/02_extract_sentinel1.js` - Restricted to VV/VH dB only

### Python Modules
1. ✅ `src/gedi_calibration.py` - Removed `ndvi_texture` and `vh_vv_ratio` from features
2. ✅ `src/indices.py` - Removed `savi()` function
3. ✅ `src/preprocessing.py` - Removed SAVI threshold, NDVI-only masking
4. ✅ `src/config.py` - Updated Sentinel1Config docstring, removed SAR from ML features
5. ✅ `src/feature_stack.py` - Added prohibition checks for SAR ratios/indices
6. ✅ `src/image_based_tree_detection.py` - Removed SAR texture tree detection

### Scripts
1. ✅ `scripts/sentinel2_qa_features.py` - NEW: Usage guard module
2. ✅ `scripts/sentinel1_disturbance_only.py` - NEW: Disturbance detection only
3. ✅ `scripts/download_gee_data.py` - Removed SAR-derived features
4. ✅ `scripts/honest_forest_analysis_pipeline.py` - Removed canopy cover/density classes
5. ✅ `scripts/fetch_gedi_data.py` - Removed "SAR fallback" promises

---

## 🚀 Migration Guide

### If Your Code Uses Sentinel-2 for Biomass:
```python
# ❌ OLD (PROHIBITED)
from src.indices import savi
canopy_cover = estimate_cover_from_ndvi(sentinel2)
biomass = ndvi_to_biomass(sentinel2)

# ✅ NEW (REQUIRED)
from scripts.fetch_gedi_data import fetch_gedi_for_aoi
from src.gedi_calibration import GEDIHeightCalibrator

gedi_data = fetch_gedi_for_aoi(aoi_path, buffer_km=5)
calibrator = GEDIHeightCalibrator()
calibrator.calibrate(sentinel2_path, sentinel1_path, gedi_data)
height_map = calibrator.predict_wall_to_wall(sentinel2_path, sentinel1_path)
```

### If Your Code Uses Sentinel-1 for Biomass:
```python
# ❌ OLD (PROHIBITED)
from src.feature_stack import extract_sentinel1_features
rvi = sentinel1.get_band('RVI')
biomass = sar_to_biomass(vv, vh, rvi)

# ✅ NEW (REQUIRED)
from scripts.sentinel1_disturbance_only import detect_disturbance_simple

# Disturbance detection only - NO biomass estimation
disturbance_flag, metrics = detect_disturbance_simple(
    vv_before=vv_2023,
    vv_after=vv_2024,
    threshold_db=-3.0
)

# For biomass, use GEDI or FIA
gedi_biomass = gedi_l4a.get_agbd()  # From GEDI L4A product
```

---

## 📋 Compliance Checklist

Before deploying to production:

- [ ] All Sentinel-2 exports contain ONLY 3 indices (NDVI/EVI/NDMI)
- [ ] All Sentinel-1 exports contain ONLY 2 bands (VV/VH dB)
- [ ] No SAR ratios (VV/VH, RVI) in feature stacks
- [ ] No texture metrics in ML training
- [ ] GEDI L2A or FIA plots used for height/biomass ground truth
- [ ] All outputs tagged with `supporting_data_only` metadata
- [ ] Runtime guards (`guard_against_misuse()`) active in production
- [ ] Documentation updated to reflect restrictions
- [ ] API endpoints checked for prohibited features

---

## 📚 Additional Resources

### Standards Documents
- ESA Sentinel-1 Product Specification v3.9
- ESA Sentinel-2 Product Specification v2.0
- CEOS SAR Calibration and Validation Guide
- USFS FIA Field Methods

### Peer-Reviewed References
- Dubayah et al. (2020): "GEDI Mission" - *RSE*
- Potapov et al. (2021): "Global forest height from GEDI" - *RSE*
- Santoro et al. (2015): "Forest biomass from SAR" - *RSE*
- Chave et al. (2014): "Improved allometric models" - *GCB*

### Internal Documentation
- `README.md` - Project overview
- `docs/GEDI_INTEGRATION.md` - GEDI calibration workflow
- `docs/API_REFERENCE.md` - API endpoints (update after refactoring)

---

## ⚠️ Breaking Changes Notice

**Version:** 2.0.0  
**Date:** February 1, 2026

This refactoring introduces **breaking changes** to the API and data pipelines:

1. **Sentinel-2 exports reduced from 13 bands to 5 bands**
2. **Sentinel-1 exports reduced from 10 bands to 2 bands**
3. **Feature stacks no longer include SAR ratios or texture**
4. **`savi()` function removed from `src/indices.py`**
5. **Canopy cover/density estimation removed from pipeline**
6. **ML model feature lists updated (5 features instead of 13)**

**Impact:** Existing scripts that depend on removed features will fail with `ValueError` or `KeyError`. Update code to use GEDI/FIA calibration instead.

---

## 🆘 Support

If you need to estimate biomass or height for USA projects:

1. **Fetch GEDI L2A data:**
   ```bash
   python scripts/fetch_gedi_data.py --aoi <path> --buffer-km 5
   ```

2. **Train GEDI-calibrated model:**
   ```bash
   python scripts/plantation_carbon_estimation.py --use-gedi
   ```

3. **Or use FIA plots:**
   - Download: https://apps.fs.usda.gov/fia/datamart/
   - Join to pixels using `geopandas.sjoin()`

For questions, see `docs/FAQ.md` or file an issue.

---

**Document Version:** 1.0  
**Effective Date:** February 1, 2026  
**Review Schedule:** Annually or upon major methodology updates

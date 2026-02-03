# Implementable Functionalities

## 1. Forest/Non-Forest Mask Generation

**Purpose**: Separate vegetated forest areas from non-forest (agriculture, bare soil, water, urban)

**Input Sensors**: 
- Sentinel-2 (NDVI, EVI time series)
- Sentinel-1 (VV/VH backscatter for texture)

**Core Method**:
- Multi-temporal NDVI composite (median over 6 months)
- Adaptive threshold: pixels with NDVI > P75(local) and persistent >80% of time
- SAR texture (standard deviation) to remove agricultural crops
- Morphological opening/closing to remove small patches (<10 pixels)

**Output Type**: Binary raster (1=forest, 0=non-forest)

**Nature**: Categorical classification (not validated, model-based)

**Uncertainty**: Commission/omission errors unknown without ground truth; conservative threshold reduces false positives

---

## 2. Canopy Cover Percentage Estimation

**Purpose**: Estimate percent of ground covered by tree canopy

**Input Sensors**:
- Sentinel-2 (Red, NIR bands)
- Planet 3m (validation of local patterns)

**Core Method**:
- NDVI-based fractional cover model: `Cover% = ((NDVI - NDVI_soil) / (NDVI_veg - NDVI_soil)) × 100`
- NDVI_soil and NDVI_veg extracted from local percentiles (P5, P95)
- No field calibration—model-derived only

**Output Type**: Continuous raster (0-100%)

**Nature**: Model-derived estimate (relative accuracy, absolute values uncalibrated)

**Uncertainty**: ±10-15% typical for optical fractional cover without validation

---

## 3. Canopy Density Classification

**Purpose**: Classify forest into sparse/medium/dense categories

**Input Sensors**:
- Sentinel-2 (NDVI, NDMI)
- Planet 3m (texture: focal std dev)

**Core Method**:
- Combine canopy cover % + texture variance
- Thresholds (adaptive per scene):
  - Sparse: Cover <40% OR high texture variance (σ > 0.15)
  - Medium: Cover 40-70%, moderate texture
  - Dense: Cover >70%, low texture variance
- No fixed cutoffs—adapted to local distribution

**Output Type**: Categorical raster (3 classes: 1=sparse, 2=medium, 3=dense)

**Nature**: Relative ordinal classification

**Uncertainty**: Class boundaries arbitrary; ~70-80% agreement expected between sensors

---

## 4. Plantation vs Natural Forest Pattern Detection

**Purpose**: Identify geometric patterns characteristic of plantations

**Input Sensors**:
- Planet 3m (spatial patterns)
- Sentinel-2 (phenology)

**Core Method**:
- Spatial autocorrelation (Moran's I) on Planet NDVI
- Fourier transform to detect periodic spacing
- Regular patterns (high autocorrelation, dominant frequency) → plantation
- Heterogeneous patterns → natural forest
- Temporal NDVI variance: plantations show lower seasonal variation

**Output Type**: Binary raster (1=plantation-like, 0=natural-like)

**Nature**: Pattern-based classification (not species-level)

**Uncertainty**: Cannot distinguish between plantation types; mixed stands may be ambiguous

---

## 5. Canopy Texture & Structural Heterogeneity

**Purpose**: Quantify spatial complexity of canopy structure

**Input Sensors**:
- Planet 3m (primary for fine-scale texture)
- Sentinel-2 (coarse-scale patterns)

**Core Method**:
- GLCM (Gray-Level Co-occurrence Matrix) metrics:
  - Entropy (randomness)
  - Homogeneity (uniformity)
  - Contrast (local variability)
- Focal statistics: standard deviation, coefficient of variation
- Lacunarity analysis (gap size distribution)

**Output Type**: Continuous rasters (unitless texture indices)

**Nature**: Relative structural metrics (higher values = more heterogeneous)

**Uncertainty**: No ecological interpretation without field data; spatial patterns only

---

## 6. Temporal Disturbance & Recovery Detection

**Purpose**: Identify canopy changes (loss, gain, disturbance, regrowth)

**Input Sensors**:
- Sentinel-2 time series (2023-2024, monthly composites)
- Sentinel-1 (cloud-penetrating SAR for validation)

**Core Method**:
- BFAST (Breaks For Additive Season and Trend) on NDVI time series
- Detect breakpoints: NDVI drops >0.15 within 3 months = disturbance
- Recovery: sustained NDVI increase >0.1 over 6 months
- Change vector analysis: magnitude = √(ΔNDVI² + ΔSWIR²)

**Output Type**: 
- Disturbance map (year + magnitude)
- Recovery rate map (NDVI gain per month)
- Time series plots

**Nature**: Relative change detection (no attribution of cause)

**Uncertainty**: Small-scale changes (<0.5 ha) may be missed; cannot distinguish natural vs anthropogenic drivers

---

## 7. Relative Biomass Proxy Index (NOT Absolute Biomass)

**Purpose**: Generate unitless proxy for spatial biomass patterns (NOT tonnes/ha)

**Input Sensors**:
- Sentinel-2 (NDVI, NDMI, canopy cover)
- Sentinel-1 (VV, VH backscatter)

**Core Method**:
- Combine multiple features using normalized scaling:
  ```
  Biomass_Proxy = 0.4×NDVI_norm + 0.3×Cover_norm + 0.3×SAR_norm
  ```
- Normalize each input to 0-1 range using local min/max
- **NOT calibrated to field data**
- **NOT convertible to tonnes/ha**

**Output Type**: Continuous raster (0-1 unitless index)

**Nature**: Relative spatial pattern (high vs low biomass areas)

**Uncertainty**: No absolute accuracy; correlations with biomass in literature (~R²=0.6-0.7) but site-specific calibration absent

**Critical Limitation**: This is a PROXY INDEX, not biomass estimation. Cannot be used for carbon credits.

---

## 8. Vegetation Indices Time Series

**Purpose**: Track canopy vigor and phenology

**Input Sensors**:
- Sentinel-2 (monthly composites)

**Core Method**:
- Calculate indices per date:
  - NDVI: (NIR - Red) / (NIR + Red)
  - EVI: 2.5 × (NIR - Red) / (NIR + 6×Red - 7.5×Blue + 1)
  - NDMI: (NIR - SWIR1) / (NIR + SWIR1)
- Extract zonal statistics per forest patch
- Plot time series with confidence intervals (±1 std dev)

**Output Type**: Time series arrays + CSV exports

**Nature**: Dimensionless indices (relative to sensor calibration)

**Uncertainty**: Sensor noise, atmospheric effects, cloud contamination may introduce artifacts

---

## 9. Canopy Cover Change Maps

**Purpose**: Visualize areas of gain/loss

**Input Sensors**:
- Sentinel-2 (start + end dates)

**Core Method**:
- Δ Canopy Cover = Cover_2024 - Cover_2023
- Classify:
  - Loss: Δ < -10%
  - Stable: -10% ≤ Δ ≤ +10%
  - Gain: Δ > +10%

**Output Type**: Categorical raster (3 classes) + magnitude raster (continuous)

**Nature**: Relative change (model-derived cover estimates)

**Uncertainty**: Propagates uncertainty from cover estimation (±10-15% per date)

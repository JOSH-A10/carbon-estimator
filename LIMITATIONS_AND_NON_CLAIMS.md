# Limitations & Non-Claims

## Data Constraints

### Missing Ground Truth
- **No field plots**: Tree counts, species, DBH, height measurements absent
- **No LiDAR**: Canopy height models and vertical structure unavailable
- **No validation data**: Accuracy metrics cannot be computed
- **Consequence**: All classification accuracies are estimates from literature, not site-specific

### Sensor Limitations
- **Spatial resolution**: Planet 3m can visualize large crowns but cannot reliably separate touching trees
- **Spectral resolution**: 4-5 multispectral bands insufficient for species discrimination (requires hyperspectral >100 bands)
- **Temporal gaps**: Cloud cover creates gaps in Sentinel-2 time series
- **SAR saturation**: Sentinel-1 C-band saturates at ~100-150 t/ha in dense forests

## Output Interpretations

### Canopy Cover (%)
- **What it shows**: Estimated percentage of ground covered by canopy
- **What it does NOT show**: Exact cover (±10-15% uncertainty)
- **Limitation**: Endmembers (soil, vegetation) extracted from image, not field-measured

### Forest Mask
- **What it shows**: Areas classified as forest vs non-forest based on NDVI persistence
- **What it does NOT show**: Forest definition may not match legal/ecological definitions
- **Limitation**: Threshold is adaptive (scene-specific), not universal

### Canopy Density Classes
- **What it shows**: Ordinal ranking (sparse < medium < dense)
- **What it does NOT show**: Exact tree spacing or stand density (stems/ha)
- **Limitation**: Class boundaries derived from data clustering, not field-validated thresholds

### Relative Biomass Proxy
- **What it shows**: Spatial patterns of relative biomass (high vs low areas within scene)
- **What it does NOT show**: Absolute biomass in tonnes/ha or carbon in tonnes C/ha
- **Limitation**: NOT calibrated to field data; cannot be converted to absolute values
- **NOT SUITABLE FOR**: Carbon stock monetization, registry submission, policy compliance

### Temporal Change Detection
- **What it shows**: Areas with NDVI increases/decreases indicating canopy change
- **What it does NOT show**: Cause of change (fire vs logging vs natural), exact date of disturbance
- **Limitation**: Small-scale changes (<0.5 ha) may be missed at 10m resolution

## Uncertainty Quantification

### Sources of Uncertainty
1. **Model assumptions**: Fractional cover models, NDVI-biomass relationships
2. **Sensor calibration**: Atmospheric correction, radiometric consistency
3. **Classification thresholds**: Adaptive but not validated
4. **Temporal variability**: Phenology, seasonality effects
5. **Spatial heterogeneity**: Mixed pixels, edge effects

### Typical Uncertainty Ranges (Literature-Based, NOT Site-Specific)
- Forest/non-forest: 85-92% agreement (tropical regions)
- Canopy cover: ±10-15%
- Density classes: 70-80% class agreement
- Biomass proxy: R² = 0.6-0.7 correlation (but NO absolute calibration)
- Change detection: 80-90% for large disturbances, 50-70% for small gaps

**CRITICAL**: These are general estimates from literature, NOT validated for this specific site.

## What This Project Cannot Support

### ❌ Carbon Stock Monetization
- **Reason**: VCS, Gold Standard require field plots, <30% uncertainty, third-party verification
- **Our uncertainty**: >100% for absolute biomass estimates (when attempted)
- **Missing**: Baseline inventory, additionality proof, leakage assessment

### ❌ Legal Forest Definition
- **Reason**: Legal definitions vary (e.g., "minimum 0.5 ha, 10% cover, 5m height")
- **Our output**: Model-based canopy detection, not legal compliance
- **Missing**: Height measurements, exact area thresholds, regulatory validation

### ❌ Biodiversity Assessment
- **Reason**: Biodiversity requires species identification and habitat structure
- **Our output**: Structural patterns (texture, heterogeneity) only
- **Missing**: Species lists, functional diversity, ground fauna

### ❌ Timber Volume Estimation
- **Reason**: Requires DBH, height, stem density, species-specific form factors
- **Our output**: Canopy-level metrics only
- **Missing**: Tree-level measurements, wood density, merchantable volume equations

### ❌ Ecosystem Services Valuation
- **Reason**: Valuation requires quantitative ecosystem service flows (water, pollination, etc.)
- **Our output**: Canopy structure proxies only
- **Missing**: Hydrological models, pollinator surveys, economic data

## Appropriate Use Cases

### ✅ Suitable For
1. **Landscape-level monitoring**: Track canopy changes over time
2. **Preliminary assessment**: Identify areas needing field visits
3. **Comparative analysis**: Compare different management zones (relative, not absolute)
4. **Change alerts**: Detect disturbances for rapid response
5. **Stratified sampling design**: Use density classes to guide field plot placement
6. **Academic research**: Remote sensing methods development, algorithm testing

### ❌ NOT Suitable For
1. **Carbon stock monetization**: No registry compliance
2. **Legal deforestation claims**: No validated forest definition
3. **Timber inventory**: No tree-level measurements
4. **Species conservation**: No species identification
5. **Absolute biomass reporting**: No field calibration
6. **Policy enforcement**: No ground truth verification

## Risk of Misinterpretation

### Common Misinterpretations to AVOID
- ❌ "Relative biomass proxy" ≠ "Carbon stock in tonnes/ha"
- ❌ "Model-derived tree count" ≠ "Actual tree census"
- ❌ "Canopy cover %" ≠ "Forest cover" (legal definition)
- ❌ "NDVI increase" ≠ "Reforestation success" (could be agriculture)
- ❌ "Texture heterogeneity" ≠ "Biodiversity" (structure ≠ species)

### Recommended Disclaimers for Reports
> "All forest metrics are model-derived from satellite imagery without field validation. Outputs represent spatial patterns and relative comparisons within the study area. Absolute values (e.g., biomass in tonnes/ha) are not provided due to absence of ground truth calibration. Results are suitable for landscape monitoring and research but NOT for carbon stock monetization, legal forest definition, or policy enforcement."

## Future Data Needs

### To Achieve Absolute Biomass (t/ha)
- Field plots: minimum 30-50 plots stratified by density class
- Measurements: DBH, height, species for all trees >10 cm DBH
- Destructive sampling: 5-10 trees for local allometry (or use published equations with caution)
- LiDAR: Canopy height model for height estimation

### To Achieve Species Identification
- Hyperspectral imagery: 100+ bands, 1-5m resolution
- Field-validated training data: species labels for 50+ samples per species
- Phenological time series: Multi-year NDVI curves if deciduous species present

### To Achieve MRV Compliance
- Baseline inventory: Pre-project field plots
- Monitoring plots: Permanent sample plots remeasured annually
- QA/QC protocols: Third-party verification
- Conservative deductions: 15-30% buffer for uncertainty

## Honest Communication

This project prioritizes **scientific integrity** over inflated claims. Remote sensing is a powerful tool for landscape monitoring, but it has clear limitations without ground truth. By explicitly stating what we CAN and CANNOT do, we build credible, defensible analyses suitable for academic evaluation and real-world forestry decision-making.

**Our commitment**: No tree counts, no species ID, no absolute biomass—only honest, transparent remote sensing analysis.

# Corrected Project Scope

## Project Title
**"Multi-Sensor Analysis of Canopy Dynamics, Structural Patterns, and Relative Biomass Proxies in Tropical Landscapes Using Planet and Sentinel Data"**

## Project Summary
This project estimates forest carbon stock using freely available remote sensing datasets. It does not generate carbon credits and is not intended for registry submission.

This project uses multi-sensor remote sensing (PlanetScope 3m, Sentinel-2 10m, Sentinel-1 SAR) to characterize canopy-level forest structure, detect temporal changes, and generate relative biomass proxy indices. **All outputs are model-derived estimates without field validation**. The project explicitly does NOT attempt individual tree detection, species identification, or absolute biomass quantification in tonnes/hectare. Results are suitable for landscape-level monitoring, change detection, and preliminary forest characterization, but NOT for carbon stock monetization. Conservative uncertainty estimates are provided for all outputs, acknowledging the absence of ground truth data.

## Defensible Objectives

1. **Generate forest/non-forest masks** using multi-temporal Sentinel-2 NDVI and SAR texture with morphological filtering

2. **Estimate canopy cover percentage** (model-derived, 0-100%) using adaptive NDVI thresholding calibrated to local conditions

3. **Classify canopy density** into ordinal classes (sparse <40%, medium 40-70%, dense >70%) based on combined optical-SAR features

4. **Detect temporal disturbances and recovery** using Sentinel-2 time series (2023-2024) and change vector analysis

5. **Differentiate plantation vs natural forest patterns** using spatial regularity metrics from Planet 3m texture analysis

6. **Generate relative biomass proxy indices** (unitless, 0-1 normalized) combining NDVI, canopy cover, and SAR backscatter—NOT absolute tonnes/ha

7. **Characterize canopy structural heterogeneity** using texture metrics (GLCM entropy, focal variance) from Planet imagery

---

## ❌ Explicit Non-Claims

This project **does NOT**:
- Count individual trees
- Detect or delineate tree crowns
- Identify species
- Estimate tree height or DBH
- Provide absolute biomass in tonnes/hectare
- Generate carbon stocks for monetization or registry submission
- Claim any outputs are field-validated

---

## Data Constraints

**Available**:
- PlanetScope 3m multispectral (4-band)
- Sentinel-2 10m L2A (multi-temporal)
- Sentinel-1 SAR (VV, VH polarizations)

**NOT Available**:
- Field plots or inventory data
- LiDAR or stereo imagery
- Species ground truth
- Crown annotations
- Biomass calibration samples

**Consequence**: All outputs are relative, proxy-based, or model-derived without external validation.

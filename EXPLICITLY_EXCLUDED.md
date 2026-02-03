# Explicitly Excluded Functionalities

## ❌ 1. Individual Tree Detection

**Why Excluded**: Planet 3m resolution can visualize large crowns but cannot reliably separate touching crowns in closed-canopy forests without LiDAR-derived canopy height models for validation.

---

## ❌ 2. Tree Counting

**Why Excluded**: Accurate tree enumeration requires validated crown delineation, which is infeasible at 3m resolution without ground truth to assess commission/omission errors (typically >50% uncertainty).

---

## ❌ 3. Crown Delineation

**Why Excluded**: Watershed and local maxima algorithms produce unreliable results in dense canopy without stereo imagery or LiDAR to distinguish individual tree boundaries from merged crowns.

---

## ❌ 4. Species Identification

**Why Excluded**: Multispectral imagery (4-5 bands) lacks spectral resolution to differentiate tree species, which requires hyperspectral data (>100 bands) and field-validated training samples.

---

## ❌ 5. Tree Height Estimation

**Why Excluded**: Passive optical sensors cannot measure vertical structure without stereo photogrammetry (requires sub-meter resolution + oblique angles) or LiDAR point clouds.

---

## ❌ 6. DBH (Diameter at Breast Height) Estimation

**Why Excluded**: DBH estimation requires species-specific allometric equations (crown diameter → DBH) calibrated with field measurements, which are unavailable for this site.

---

## ❌ 7. Absolute Biomass Quantification (tonnes/ha)

**Why Excluded**: Biomass models (e.g., AGB = f(DBH, Height, Wood Density)) require field-calibrated allometry and ground truth plots; optical/SAR data saturate at high biomass without site-specific calibration.

---

## ❌ 8. Carbon Stock Estimation for Credits

**Why Excluded**: Carbon credit standards (VCS, Gold Standard) require field inventory, conservative uncertainty deductions (<30%), and third-party verification—none of which are met by remote sensing alone.

---

## ❌ 9. MRV-Compliant Monitoring

**Why Excluded**: Monitoring, Reporting, and Verification (MRV) for carbon projects mandates field-validated baselines, quality assurance/quality control (QA/QC) protocols, and uncertainty quantification with ground truth.

---

## ❌ 10. Exact Validation Accuracy Claims

**Why Excluded**: Without field plots or independent reference data, accuracy metrics (e.g., "92% accuracy") cannot be computed; all assessments are internal model consistency checks only.

---

## Note on Previous Pipeline

The previous `run_carbon_project_tree_count.py` pipeline incorrectly:
- Used literature-based tree density (e.g., "400 trees/ha") as if it were detected from imagery
- Estimated DBH from "canopy vigor" (NDVI) without calibration
- Calculated carbon stocks using assumed allometry
- Resulted in >100% uncertainty

**This was extrapolation, not remote sensing detection.**

All such functionalities have been removed or clearly relabeled as "proxy indices" in the corrected implementation.

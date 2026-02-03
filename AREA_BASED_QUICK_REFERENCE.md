# Area-Based Carbon Estimation Quick Reference

**Last Updated:** February 1, 2026

---

## 🚀 QUICK START (3 COMMANDS)

```bash
# 1. Install dependencies (if not already installed)
pip install numpy rasterio geopandas shapely

# 2. Calculate carbon from existing data
python -c "
from src.area_based_carbon import calculate_area_based_carbon
result = calculate_area_based_carbon(
    forest_area_ha=100.0,
    mean_agb_Mg_ha=150.0,
    agb_uncertainty_Mg_ha=20.0
)
print(f'Total Carbon: {result.total_carbon_Mg:.2f} Mg C')
print(f'Total CO2e: {result.total_co2e_Mg:.2f} Mg CO2e')
print(f'Uncertainty: ±{result.uncertainty_percent:.1f}%')
"

# 3. Run complete USA workflow
python scripts/gedi_l4a_authoritative.py --bbox W S E N --output gedi.geojson
python scripts/usa_forest_carbon_estimation.py --gedi-geojson gedi.geojson --forest-mask mask.tif --output carbon.json
```

---

## ✅ CORRECT USAGE

### Basic Example

```python
from src.area_based_carbon import calculate_area_based_carbon

# Input: Forest area + GEDI L4A biomass
result = calculate_area_based_carbon(
    forest_area_ha=1250.0,      # From forest mask
    mean_agb_Mg_ha=147.3,       # From GEDI L4A
    agb_uncertainty_Mg_ha=18.4  # From GEDI L4A (optional)
)

# Output: Landscape-scale carbon stock
print(f"Total AGB: {result.total_agb_Mg:.2f} Mg")
print(f"Total Carbon: {result.total_carbon_Mg:.2f} Mg C")
print(f"Total CO₂e: {result.total_co2e_Mg:.2f} Mg CO₂e")
print(f"Uncertainty: ±{result.uncertainty_percent:.1f}%")
```

### JSON Output

```python
import json

result = calculate_area_based_carbon(...)
output = result.to_dict()

with open('carbon_results.json', 'w') as f:
    json.dump(output, f, indent=2)

# Output format:
{
  "aoi_area_ha": 1250.0,
  "forest_area_ha": 1250.0,
  "mean_agb_Mg_ha": 147.3,
  "total_agb_Mg": 184125.0,
  "total_carbon_Mg": 86538.75,
  "total_co2e_Mg": 317587.2,
  "carbon_Mg_ha": 69.23,
  "co2e_Mg_ha": 254.07,
  "uncertainty_percent": 17.3,
  "methodology": "GEDI L4A area-based biomass estimation"
}
```

---

## ❌ FORBIDDEN USAGE

### DO NOT: Use tree counts

```python
# ❌ WRONG - Will raise TreeBasedInputError
result = calculate_area_based_carbon(
    forest_area_ha=100.0,
    mean_agb_Mg_ha=150.0,
    tree_count=5000  # ← FORBIDDEN
)
```

### DO NOT: Use species for calculations

```python
# ❌ WRONG - Will raise TreeBasedInputError
result = calculate_area_based_carbon(
    forest_area_ha=100.0,
    mean_agb_Mg_ha=150.0,
    species="teak"  # ← FORBIDDEN (when used in calculations)
)
```

### DO NOT: Use height as input

```python
# ❌ WRONG - Will raise TreeBasedInputError
result = calculate_area_based_carbon(
    forest_area_ha=100.0,
    height_m=25.0,  # ← FORBIDDEN
    # Use mean_agb_Mg_ha instead!
)
```

### DO NOT: Expect per-tree outputs

```python
# ❌ WRONG - KeyError
carbon_per_tree = result['carbon_per_tree_kg']  # ← Key doesn't exist

# ✅ CORRECT - Use landscape totals
total_carbon = result['total_carbon_Mg']
carbon_density = result['carbon_Mg_ha']
```

---

## 📊 REQUIRED OUTPUT FORMAT

```json
{
  "aoi_area_ha": 1250.0,
  "forest_area_ha": 412.6,
  "mean_agb_Mg_ha": 147.3,
  "total_agb_Mg": 60762.0,
  "total_carbon_Mg": 28558.1,
  "total_co2e_Mg": 104757.2,
  "uncertainty_percent": 14.9,
  "methodology": "GEDI L4A area-based biomass estimation"
}
```

**Forbidden Keys (will fail validation):**
- `carbon_per_tree` ❌
- `carbon_per_species` ❌
- `estimated_number_of_trees` ❌
- `tree_count` ❌
- `trees_per_hectare` ❌

---

## 🔒 IPCC DEFAULT FACTORS (DO NOT MODIFY)

```python
CARBON_FRACTION = 0.47  # Carbon content of dry biomass
CO2E_CONVERSION = 3.67  # CO₂ equivalent factor (44/12)

# Usage (automatic in module):
Carbon_Mg = Total_AGB_Mg × 0.47
CO2e_Mg = Carbon_Mg × 3.67
```

---

## 🎯 INPUT REQUIREMENTS

| Parameter | Type | Units | Source | Required |
|-----------|------|-------|--------|----------|
| `forest_area_ha` | float | hectares | Forest mask / AOI | ✅ Yes |
| `mean_agb_Mg_ha` | float | Mg/ha | GEDI L4A | ✅ Yes |
| `agb_uncertainty_Mg_ha` | float | Mg/ha | GEDI L4A | ⚠️ Optional (default: 15%) |

**Forbidden Inputs:**
- `tree_count` ❌
- `species` (required) ❌
- `dbh` ❌
- `height` (as biomass input) ❌
- Any per-tree parameters ❌

---

## 📐 UNCERTAINTY CALCULATION

Uncertainty is propagated in quadrature (independent errors):

```
Total_Uncertainty = √(GEDI² + Mask² + IPCC²)
                  = √(15² + 8² + 3²)
                  = √(225 + 64 + 9)
                  = √298
                  ≈ 17.3%
```

**Typical Values:**
- GEDI L4A: ±10-20% (from GEDI uncertainty fields)
- Forest mask: ±5-10% (classification accuracy)
- IPCC factors: ±3% (literature range)
- **Total: ±12-25%** (suitable for USFS/EPA)

---

## 🔧 COMMON WORKFLOWS

### Workflow 1: Python Script

```python
from src.area_based_carbon import calculate_area_based_carbon
import json

# Input data
forest_area_ha = 1250.0
mean_agb_Mg_ha = 147.3
agb_uncertainty_Mg_ha = 18.4

# Calculate carbon
result = calculate_area_based_carbon(
    forest_area_ha=forest_area_ha,
    mean_agb_Mg_ha=mean_agb_Mg_ha,
    agb_uncertainty_Mg_ha=agb_uncertainty_Mg_ha
)

# Save results
with open('carbon_results.json', 'w') as f:
    json.dump(result.to_dict(), f, indent=2)

print(f"✓ Total Carbon: {result.total_carbon_Mg:,.2f} Mg C")
print(f"✓ Total CO₂e: {result.total_co2e_Mg:,.2f} Mg CO₂e")
print(f"✓ Uncertainty: ±{result.uncertainty_percent:.1f}%")
```

### Workflow 2: Command Line

```bash
# Direct Python execution
python -c "
from src.area_based_carbon import calculate_area_based_carbon
import json

result = calculate_area_based_carbon(
    forest_area_ha=1250.0,
    mean_agb_Mg_ha=147.3,
    agb_uncertainty_Mg_ha=18.4
)

print(json.dumps(result.to_dict(), indent=2))
" > carbon_results.json
```

### Workflow 3: Complete USA Pipeline

```bash
# Step 1: Fetch GEDI L4A biomass
python scripts/gedi_l4a_authoritative.py \
    --bbox -122.5 37.5 -122.0 38.0 \
    --start-date 2023-01-01 \
    --end-date 2023-12-31 \
    --output gedi_l4a.geojson

# Step 2: Calculate carbon
python scripts/usa_forest_carbon_estimation.py \
    --gedi-geojson gedi_l4a.geojson \
    --forest-mask forest_mask.tif \
    --output carbon_results.json

# Step 3: View results
cat carbon_results.json | jq '.carbon.total_carbon_Mg'
```

---

## 🚨 ERROR HANDLING

### TreeBasedInputError

**When:** Forbidden parameters detected (tree_count, species, etc.)

```python
from src.area_based_carbon import TreeBasedInputError

try:
    result = calculate_area_based_carbon(
        forest_area_ha=100.0,
        mean_agb_Mg_ha=150.0,
        tree_count=5000  # ← Will trigger error
    )
except TreeBasedInputError as e:
    print(f"Error: {e}")
    # Fix: Remove tree_count parameter
```

### ValueError (Input Validation)

**When:** Invalid input values

```python
# Negative area
try:
    result = calculate_area_based_carbon(
        forest_area_ha=-100.0,  # ← Invalid
        mean_agb_Mg_ha=150.0
    )
except ValueError as e:
    print(f"Error: {e}")

# Negative biomass
try:
    result = calculate_area_based_carbon(
        forest_area_ha=100.0,
        mean_agb_Mg_ha=-150.0  # ← Invalid
    )
except ValueError as e:
    print(f"Error: {e}")
```

---

## 📚 MODULE IMPORT GUIDE

### ✅ CORRECT IMPORTS (Use These)

```python
# Area-based carbon module
from src.area_based_carbon import (
    calculate_area_based_carbon,
    AreaBasedCarbonResult,
    TreeBasedInputError,
    guard_against_tree_based_inputs,
    validate_area_based_output,
    CARBON_FRACTION,
    CO2E_CONVERSION
)

# USA forest carbon workflow
from scripts.usa_forest_carbon_estimation import (
    load_forest_mask,
    aggregate_gedi_to_aoi
)

# GEDI L4A authoritative
from scripts.gedi_l4a_authoritative import (
    fetch_gedi_l4a_biomass,
    calculate_carbon_from_gedi_l4a,
    guard_against_ml_misuse
)
```

### ❌ FORBIDDEN IMPORTS (Will Raise Errors)

```python
# ❌ These will raise ImportError:
from src.trees import detect_trees  # TreeBasedEstimationError
from src.individual_tree_detection import calculate_per_tree_carbon  # PerTreeEstimationError
from scripts.plantation_carbon_estimation import estimate_plantation_carbon  # Prints warnings
```

---

## 🔍 VALIDATION CHECKLIST

Before using results for carbon accounting:

- [ ] Input uses `forest_area_ha` (not tree_count)
- [ ] Input uses `mean_agb_Mg_ha` from GEDI L4A
- [ ] No tree-based parameters in function call
- [ ] Output contains `total_carbon_Mg` and `total_co2e_Mg`
- [ ] Output does NOT contain per-tree keys
- [ ] Uncertainty is ±12-25% (not ±35-45%)
- [ ] Methodology states "GEDI L4A area-based"
- [ ] IPCC factors are 0.47 and 3.67
- [ ] No species used in calculations
- [ ] Results are landscape-scale (not per-tree)

---

## 💡 TIPS & BEST PRACTICES

### 1. Use GEDI L4A Directly

```python
# ✅ CORRECT - Use GEDI L4A biomass
mean_agb = gedi_data['statistics']['mean_agbd_Mg_ha']

# ❌ WRONG - Don't predict biomass from height
mean_agb = predict_biomass_from_height(height_m)  # NO!
```

### 2. Validate Output Format

```python
from src.area_based_carbon import validate_area_based_output

result = calculate_area_based_carbon(...)
output = result.to_dict()

# This will raise ValueError if per-tree keys found
validate_area_based_output(output)
```

### 3. Document Methodology

```python
result = calculate_area_based_carbon(...)
print(f"Methodology: {result.methodology}")
# Output: "GEDI L4A area-based biomass estimation"

# Always include in reports:
# - Data source: GEDI L4A
# - Calibration: USFS FIA plots
# - Conversion: IPCC defaults (0.47, 3.67)
# - Method: Area-weighted aggregation
```

### 4. Handle Missing GEDI Data

```python
# If GEDI coverage is sparse:
if footprint_count < 10:
    logger.warning(f"Low GEDI coverage ({footprint_count} footprints). "
                   f"Consider expanding date range or using FIA fallback.")
```

### 5. Report Uncertainty Components

```python
# Break down uncertainty sources
print(f"Uncertainty sources:")
print(f"  GEDI L4A: ±{gedi_uncertainty_pct:.1f}%")
print(f"  Forest mask: ±8.0%")
print(f"  IPCC factors: ±3.0%")
print(f"  Total (quadrature): ±{total_uncertainty_pct:.1f}%")
```

---

## 🆘 TROUBLESHOOTING

| Issue | Cause | Fix |
|-------|-------|-----|
| `TreeBasedInputError` | Forbidden parameter (tree_count, species) | Remove tree-based parameters |
| `ValueError: Forest area must be positive` | Negative or zero area | Check forest mask calculation |
| `ImportError: trees.py module is DEPRECATED` | Trying to import deprecated module | Use `area_based_carbon.py` instead |
| `KeyError: 'carbon_per_tree'` | Expecting per-tree output | Use landscape totals (`total_carbon_Mg`) |
| High uncertainty (>25%) | Poor GEDI coverage or mask quality | Expand date range, improve mask |
| Low GEDI footprint count | Small AOI or short time period | Increase AOI size or date range |

---

## 📞 GETTING HELP

1. **Documentation:**
   - Full guide: `TREE_TO_AREA_REFACTORING.md`
   - GEDI usage: `GEDI_USAGE_REFACTORING.md`
   - USA workflow: `QUICKSTART_USA_CARBON.md`

2. **Example Code:**
   - Module: `src/area_based_carbon.py` (has `if __name__ == "__main__"` example)
   - Script: `scripts/usa_forest_carbon_estimation.py`

3. **Common Errors:**
   - See "TROUBLESHOOTING" section in `TREE_TO_AREA_REFACTORING.md`

---

## 📊 COMPARISON TABLE

| Feature | Tree-Based (OLD) | Area-Based (NEW) |
|---------|-----------------|------------------|
| Input | tree_count + species | forest_area_ha + mean_agb_Mg_ha |
| Biomass | ML-predicted | GEDI L4A authoritative |
| Uncertainty | ±35-45% | ±12-25% |
| Compliance | Research-grade | USFS/EPA suitable |
| Output | kg/tree | Mg C/ha, Mg CO₂e total |
| Species | Required | Not used |
| Height | Required | Not used |
| Tree counting | Required | Not used |

---

**Last Updated:** February 1, 2026  
**Version:** 2.0.0  
**Status:** Production Ready

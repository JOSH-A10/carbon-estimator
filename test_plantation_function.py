"""Test new estimate_carbon_area_based function"""
from scripts.plantation_carbon_estimation import estimate_carbon_area_based

print("=" * 80)
print("TESTING estimate_carbon_area_based() IN plantation_carbon_estimation.py")
print("=" * 80)

# Test 1: Basic area-based calculation
print("\nTest 1: Basic area-based calculation")
result = estimate_carbon_area_based(
    forest_area_ha=100.0,
    mean_agb_Mg_ha=150.0,
    agb_uncertainty_Mg_ha=20.0
)

print(f"✓ SUCCESS: Function works!")
print(f"  Forest area: {result['forest_area_ha']:.2f} ha")
print(f"  Mean AGB: {result['mean_agb_Mg_ha']:.2f} Mg/ha")
print(f"  Total AGB: {result['total_agb_Mg']:.2f} Mg")
print(f"  Total Carbon: {result['total_carbon_Mg']:.2f} Mg C")
print(f"  Total CO₂e: {result['total_co2e_Mg']:.2f} Mg CO₂e")
print(f"  Uncertainty: {result['uncertainty_percent']:.1f}%")
print(f"  Methodology: {result['methodology']}")

# Test 2: Without uncertainty
print("\nTest 2: Without uncertainty parameter")
result2 = estimate_carbon_area_based(
    forest_area_ha=50.0,
    mean_agb_Mg_ha=200.0
)
print(f"✓ Uncertainty: {result2['uncertainty_percent']}")

# Test 3: With tree-based inputs (should log warning but not fail)
print("\nTest 3: With tree-based inputs (should warn but continue)")
result3 = estimate_carbon_area_based(
    forest_area_ha=100.0,
    mean_agb_Mg_ha=150.0,
    tree_count=5000,
    species="teak",
    height=25.0
)
print(f"✓ Function continued despite tree-based inputs")
print(f"  Total Carbon: {result3['total_carbon_Mg']:.2f} Mg C")

print("\n" + "=" * 80)
print("ALL TESTS PASSED!")
print("=" * 80)

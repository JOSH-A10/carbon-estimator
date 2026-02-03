"""Test area-based carbon module safety guards"""
import sys
sys.path.insert(0, 'src')

from area_based_carbon import calculate_area_based_carbon, TreeBasedInputError

print("=" * 80)
print("TESTING AREA-BASED CARBON MODULE")
print("=" * 80)

# Test 1: Valid area-based input
print("\nTest 1: Valid area-based input")
try:
    result = calculate_area_based_carbon(
        forest_area_ha=1250.0,
        mean_agb_Mg_ha=147.3,
        agb_uncertainty_Mg_ha=18.4
    )
    print("✓ SUCCESS: Area-based calculation works!")
    print(f"  Total Carbon: {result.total_carbon_Mg:.2f} Mg C")
    print(f"  Total CO₂e: {result.total_co2e_Mg:.2f} Mg CO₂e")
    print(f"  Uncertainty: ±{result.uncertainty_percent:.1f}%")
except Exception as e:
    print(f"✗ FAILED: {e}")

# Test 2: Safety guard - tree_count
print("\nTest 2: Safety guard - tree_count (should fail)")
try:
    result = calculate_area_based_carbon(
        forest_area_ha=100.0,
        mean_agb_Mg_ha=150.0,
        tree_count=5000
    )
    print("✗ FAILED: Safety check didn't work - tree_count was accepted!")
except TreeBasedInputError as e:
    print("✓ SUCCESS: Safety guard caught tree_count!")
    print(f"  Error message: {str(e)[:80]}...")

# Test 3: Safety guard - species
print("\nTest 3: Safety guard - species (should fail)")
try:
    result = calculate_area_based_carbon(
        forest_area_ha=100.0,
        mean_agb_Mg_ha=150.0,
        species="teak"
    )
    print("✗ FAILED: Safety check didn't work - species was accepted!")
except TreeBasedInputError as e:
    print("✓ SUCCESS: Safety guard caught species!")
    print(f"  Error message: {str(e)[:80]}...")

# Test 4: Safety guard - height
print("\nTest 4: Safety guard - height (should fail)")
try:
    result = calculate_area_based_carbon(
        forest_area_ha=100.0,
        mean_agb_Mg_ha=150.0,
        height=25.0
    )
    print("✗ FAILED: Safety check didn't work - height was accepted!")
except TreeBasedInputError as e:
    print("✓ SUCCESS: Safety guard caught height!")
    print(f"  Error message: {str(e)[:80]}...")

# Test 5: Output validation
print("\nTest 5: Output format validation")
result = calculate_area_based_carbon(
    forest_area_ha=100.0,
    mean_agb_Mg_ha=150.0
)
output = result.to_dict()

forbidden_keys = ['carbon_per_tree', 'tree_count', 'trees_per_hectare']
found_forbidden = [key for key in forbidden_keys if key in output]

if found_forbidden:
    print(f"✗ FAILED: Output contains forbidden keys: {found_forbidden}")
else:
    print("✓ SUCCESS: Output contains only area-based metrics!")
    print(f"  Keys: {', '.join(list(output.keys())[:5])}...")

print("\n" + "=" * 80)
print("ALL TESTS COMPLETE")
print("=" * 80)

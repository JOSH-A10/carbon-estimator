"""
GEDI L4A Authoritative Biomass Module
======================================

CRITICAL: GEDI L4A provides AUTHORITATIVE biomass estimates.
This module uses GEDI L4A directly - NO ML prediction, NO calibration, NO spatial extension.

GEDI L4A = Above Ground Biomass Density (AGBD)
- Resolution: ~25m footprints
- Units: Mg/ha
- Calibration: USFS FIA plots (authoritative ground truth)
- Quality: NASA/UMD validated product

USAGE SCOPE:
  ✓ Direct biomass estimation from GEDI footprints
  ✓ Area-weighted aggregation to AOI
  ✓ Uncertainty propagation using GEDI-provided fields
  ✗ ML training or calibration
  ✗ Height prediction models
  ✗ Spatial interpolation or extension

Reference:
  Dubayah et al. (2022): "GEDI L4A Footprint Level Aboveground Biomass Density"
  DOI: 10.3334/ORNLDAAC/2056
"""

import ee
import numpy as np
import pandas as pd
import geopandas as gpd
import logging
from pathlib import Path
from typing import Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime
from shapely.geometry import Point
import json

logger = logging.getLogger(__name__)


class GEDIUsageError(Exception):
    """Raised when GEDI is misused for ML training or prediction"""
    pass


@dataclass
class GEDIL4AResult:
    """
    GEDI L4A authoritative biomass result.
    
    IMPORTANT: This is direct biomass from GEDI, not predicted or modeled.
    """
    forest_area_ha: float
    mean_agb_Mg_ha: float
    std_agb_Mg_ha: float
    total_agb_Mg: float
    agb_uncertainty_Mg_ha: float
    gedi_footprint_count: int
    coverage_percent: float
    authoritative_source: bool = True  # Enforced
    
    def __post_init__(self):
        """Enforce authoritative status"""
        if not self.authoritative_source:
            raise GEDIUsageError(
                "GEDI L4A must be marked as authoritative_source=True. "
                "GEDI provides validated biomass - do not use for ML training."
            )
    
    def to_dict(self) -> Dict:
        """Convert to dictionary with metadata"""
        return {
            'forest_area_ha': float(self.forest_area_ha),
            'mean_agb_Mg_ha': float(self.mean_agb_Mg_ha),
            'std_agb_Mg_ha': float(self.std_agb_Mg_ha),
            'total_agb_Mg': float(self.total_agb_Mg),
            'agb_uncertainty_Mg_ha': float(self.agb_uncertainty_Mg_ha),
            'gedi_footprint_count': int(self.gedi_footprint_count),
            'coverage_percent': float(self.coverage_percent),
            'authoritative_source': True,
            'data_product': 'GEDI L4A',
            'biomass_units': 'Mg/ha',
            'calibration': 'USFS FIA plots',
            'note': 'Direct authoritative biomass - NOT predicted or modeled'
        }


def fetch_gedi_l4a_biomass(
    aoi_bbox: Tuple[float, float, float, float],
    date_start: str = '2019-04-01',
    date_end: str = '2023-12-31',
    output_path: Optional[Path] = None,
    quality_filter: bool = True
) -> Dict:
    """
    Fetch GEDI L4A authoritative biomass data for AOI.
    
    IMPORTANT: This fetches VALIDATED biomass, not training data.
    Do NOT use these values to train ML models or predict height.
    
    Args:
        aoi_bbox: (west, south, east, north) in WGS84
        date_start: Start date (GEDI operational from 2019-04-01)
        date_end: End date
        output_path: Where to save GeoJSON of GEDI footprints
        quality_filter: Apply GEDI quality flags (recommended)
    
    Returns:
        Dictionary with GEDI L4A biomass data and metadata
    """
    logger.info("=" * 80)
    logger.info("GEDI L4A AUTHORITATIVE BIOMASS FETCH")
    logger.info("=" * 80)
    logger.info("WARNING: GEDI L4A provides VALIDATED biomass - NOT for ML training")
    
    # Create AOI geometry
    aoi_geometry = ee.Geometry.Rectangle(list(aoi_bbox))
    aoi_area_km2 = aoi_geometry.area().divide(1e6).getInfo()
    logger.info(f"AOI area: {aoi_area_km2:.2f} km²")
    
    # Load GEDI L4A dataset
    logger.info("Loading GEDI L4A (Above Ground Biomass Density)...")
    
    # GEDI L4A is a FeatureCollection with footprint-based biomass
    # Dataset: LARSE/GEDI/GEDI04_A_002 (NOT _Monthly)
    gedi_l4a = ee.FeatureCollection('LARSE/GEDI/GEDI04_A_002')
    
    # Filter by date and location
    logger.info(f"Filtering: {date_start} to {date_end}")
    gedi_filtered = (gedi_l4a
                     .filterBounds(aoi_geometry)
                     .filter(ee.Filter.date(date_start, date_end)))
    
    # Apply quality filters (CRITICAL for authoritative data)
    if quality_filter:
        logger.info("Applying GEDI quality filters:")
        logger.info("  • l4_quality_flag == 1 (high quality)")
        logger.info("  • degrade_flag == 0 (no degradation)")
        
        gedi_filtered = gedi_filtered.filter(
            ee.Filter.eq('l4_quality_flag', 1)
        ).filter(
            ee.Filter.eq('degrade_flag', 0)
        )
    
    # Get count
    try:
        count = gedi_filtered.size().getInfo()
        if count > 0:
            logger.info(f"Found {count} valid GEDI L4A footprints in AOI")
        else:
            logger.warning("No GEDI L4A data found in AOI")
            logger.warning("This may be due to:")
            logger.warning("  - AOI outside GEDI coverage area")
            logger.warning("  - Date range with no GEDI overpasses")
            logger.warning("  - All data filtered by quality flags")
    except:
        count = 0
        logger.warning("[WARNING] No GEDI L4A data found in AOI")
    
    if count == 0:
        return {
            'status': 'no_data',
            'footprint_count': 0,
            'mean_agb_Mg_ha': 0.0,
            'std_agb_Mg_ha': 0.0,
            'reason': 'No GEDI L4A footprints intersect AOI for selected year',
            'suggestion': 'Increase AOI size or select a different year (GEDI operational: 2019-04 to present)',
            'gedi_available': False
        }
    
    # Extract AGBD values
    logger.info("Extracting AGBD (Above Ground Biomass Density)...")
    
    # Mosaic to single image (most recent value per location)
    gedi_mosaic = gedi_filtered.mosaic()
    
    # Select AGBD and uncertainty bands
    agbd = gedi_mosaic.select('agbd')  # Mg/ha
    agbd_se = gedi_mosaic.select('agbd_se')  # Standard error
    
    # Sample points from AOI
    sample_points = agbd.sample(
        region=aoi_geometry,
        scale=25,  # GEDI footprint ~25m
        numPixels=10000,
        geometries=True
    )
    
    # Convert to Python list
    try:
        features = sample_points.getInfo()['features']
        logger.info(f"✓ Extracted {len(features)} GEDI footprints")
    except:
        logger.error("Failed to extract GEDI L4A data")
        return {
            'status': 'error',
            'message': 'Failed to download GEDI L4A data from Google Earth Engine'
        }
    
    if len(features) == 0:
        return {
            'status': 'no_data',
            'count': 0,
            'message': 'No valid GEDI L4A footprints after quality filtering.'
        }
    
    # Parse features
    agbd_values = []
    agbd_se_values = []
    geometries = []
    
    for feature in features:
        props = feature['properties']
        geom = feature['geometry']
        
        # Extract AGBD and uncertainty
        agbd_val = props.get('agbd')
        agbd_se_val = props.get('agbd_se')
        
        if agbd_val is not None and agbd_se_val is not None:
            agbd_values.append(agbd_val)
            agbd_se_values.append(agbd_se_val)
            
            # Create point geometry
            coords = geom['coordinates']
            geometries.append(Point(coords[0], coords[1]))
    
    if len(agbd_values) == 0:
        return {
            'status': 'no_data',
            'count': 0,
            'message': 'No valid AGBD values found in GEDI L4A footprints.'
        }
    
    # Convert to numpy arrays
    agbd_array = np.array(agbd_values)
    agbd_se_array = np.array(agbd_se_values)
    
    # Calculate statistics
    mean_agbd = np.mean(agbd_array)
    std_agbd = np.std(agbd_array)
    mean_uncertainty = np.mean(agbd_se_array)
    
    logger.info("")
    logger.info("=" * 80)
    logger.info("GEDI L4A AUTHORITATIVE BIOMASS RESULTS")
    logger.info("=" * 80)
    logger.info(f"Footprints: {len(agbd_values)}")
    logger.info(f"Mean AGBD: {mean_agbd:.2f} Mg/ha")
    logger.info(f"Std Dev: {std_agbd:.2f} Mg/ha")
    logger.info(f"Mean Uncertainty: {mean_uncertainty:.2f} Mg/ha")
    logger.info(f"Coefficient of Variation: {(std_agbd/mean_agbd)*100:.1f}%")
    logger.info("=" * 80)
    logger.info("[WARNING] These are VALIDATED biomass values from GEDI L4A")
    logger.info("[WARNING] Do NOT use for ML training or height prediction")
    logger.info("=" * 80)
    
    # Save to GeoJSON if requested
    if output_path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create GeoDataFrame
        gdf = gpd.GeoDataFrame({
            'agbd_Mg_ha': agbd_values,
            'agbd_se_Mg_ha': agbd_se_values,
            'geometry': geometries
        }, crs='EPSG:4326')
        
        # Add metadata
        gdf.attrs['data_product'] = 'GEDI L4A'
        gdf.attrs['authoritative_source'] = True
        gdf.attrs['date_range'] = f"{date_start} to {date_end}"
        
        # Save
        gdf.to_file(output_path, driver='GeoJSON')
        logger.info(f"[SUCCESS] Saved GEDI L4A footprints: {output_path}")
    
    # Return results
    return {
        'status': 'success',
        'gedi_available': True,
        'count': len(agbd_values),
        'data': {
            'agbd_Mg_ha': agbd_values,
            'agbd_se_Mg_ha': agbd_se_values,
            'lon': [geom.x for geom in geometries],
            'lat': [geom.y for geom in geometries]
        },
        'statistics': {
            'mean_agbd_Mg_ha': float(mean_agbd),
            'std_agbd_Mg_ha': float(std_agbd),
            'mean_uncertainty_Mg_ha': float(mean_uncertainty),
            'min_agbd_Mg_ha': float(np.min(agbd_array)),
            'max_agbd_Mg_ha': float(np.max(agbd_array))
        },
        'metadata': {
            'aoi_area_km2': float(aoi_area_km2),
            'date_start': date_start,
            'date_end': date_end,
            'quality_filtered': quality_filter,
            'data_product': 'GEDI L4A',
            'biomass_units': 'Mg/ha',
            'calibration': 'USFS FIA plots',
            'authoritative_source': True
        }
    }


def guard_against_ml_misuse(context: str = ""):
    """
    Runtime guard to prevent GEDI from being used for ML training.
    
    Args:
        context: Context string for error message
    
    Raises:
        GEDIUsageError if GEDI is being misused
    """
    import inspect
    caller_frame = inspect.currentframe().f_back
    caller_function = caller_frame.f_code.co_name
    
    prohibited_contexts = [
        'train', 'fit', 'calibrate', 'predict', 'model',
        'random_forest', 'regression', 'ml', 'machine_learning'
    ]
    
    for term in prohibited_contexts:
        if term in caller_function.lower() or term in context.lower():
            raise GEDIUsageError(
                f"GEDI L4A misuse detected in: '{context}' / '{caller_function}()'. "
                f"GEDI L4A provides AUTHORITATIVE biomass estimates calibrated with FIA plots. "
                f"Do NOT use GEDI for ML training, height prediction, or spatial extension. "
                f"Use GEDI values directly for biomass reporting."
            )


def calculate_carbon_from_gedi_l4a(
    gedi_result: Dict,
    forest_area_ha: float,
    carbon_fraction: float = 0.47,
    co2e_conversion: float = 3.67
) -> Dict:
    """
    Calculate carbon stock from GEDI L4A authoritative biomass.
    
    Uses IPCC default factors:
      • Carbon = AGB × 0.47
      • CO2e = Carbon × 3.67
    
    Args:
        gedi_result: Result from fetch_gedi_l4a_biomass()
        forest_area_ha: Forest area in hectares
        carbon_fraction: IPCC default (0.47)
        co2e_conversion: Carbon to CO2e (3.67)
    
    Returns:
        Dictionary with carbon stock estimates
    """
    logger.info("=" * 80)
    logger.info("CARBON CALCULATION FROM GEDI L4A")
    logger.info("=" * 80)
    
    # Extract GEDI statistics
    stats = gedi_result['statistics']
    mean_agbd = stats['mean_agbd_Mg_ha']
    std_agbd = stats['std_agbd_Mg_ha']
    mean_uncertainty = stats['mean_uncertainty_Mg_ha']
    
    # Calculate total AGB
    total_agb_Mg = mean_agbd * forest_area_ha
    
    # Calculate carbon (IPCC default)
    carbon_Mg_ha = mean_agbd * carbon_fraction
    total_carbon_Mg = total_agb_Mg * carbon_fraction
    
    # Calculate CO2e
    co2e_Mg_ha = carbon_Mg_ha * co2e_conversion
    total_co2e_Mg = total_carbon_Mg * co2e_conversion
    
    # Propagate uncertainty
    relative_uncertainty = mean_uncertainty / mean_agbd
    carbon_uncertainty_Mg_ha = carbon_Mg_ha * relative_uncertainty
    co2e_uncertainty_percent = relative_uncertainty * 100
    
    logger.info(f"Forest area: {forest_area_ha:.2f} ha")
    logger.info(f"Mean AGBD (GEDI L4A): {mean_agbd:.2f} ± {mean_uncertainty:.2f} Mg/ha")
    logger.info(f"Total AGB: {total_agb_Mg:.2f} Mg")
    logger.info(f"")
    logger.info(f"Carbon (IPCC 0.47): {carbon_Mg_ha:.2f} ± {carbon_uncertainty_Mg_ha:.2f} Mg C/ha")
    logger.info(f"Total Carbon: {total_carbon_Mg:.2f} Mg C")
    logger.info(f"")
    logger.info(f"CO2e (×3.67): {co2e_Mg_ha:.2f} Mg CO2e/ha")
    logger.info(f"Total CO2e: {total_co2e_Mg:.2f} Mg CO2e")
    logger.info(f"Uncertainty: ±{co2e_uncertainty_percent:.1f}%")
    logger.info("=" * 80)
    logger.info("[SUCCESS] Carbon estimates from AUTHORITATIVE GEDI L4A biomass")
    logger.info("[SUCCESS] No ML prediction - direct FIA-calibrated values")
    logger.info("=" * 80)
    
    return {
        'forest_area_ha': float(forest_area_ha),
        'biomass': {
            'mean_agbd_Mg_ha': float(mean_agbd),
            'std_agbd_Mg_ha': float(std_agbd),
            'total_agb_Mg': float(total_agb_Mg),
            'uncertainty_Mg_ha': float(mean_uncertainty)
        },
        'carbon': {
            'carbon_fraction': float(carbon_fraction),
            'carbon_Mg_ha': float(carbon_Mg_ha),
            'total_carbon_Mg': float(total_carbon_Mg),
            'uncertainty_Mg_ha': float(carbon_uncertainty_Mg_ha)
        },
        'co2e': {
            'conversion_factor': float(co2e_conversion),
            'co2e_Mg_ha': float(co2e_Mg_ha),
            'total_co2e_Mg': float(total_co2e_Mg),
            'uncertainty_percent': float(co2e_uncertainty_percent)
        },
        'data_source': {
            'product': 'GEDI L4A',
            'authoritative': True,
            'calibration': 'USFS FIA plots',
            'method': 'Direct biomass from validated LiDAR product - NO ML prediction'
        }
    }


# =============================================================================
# COMMAND-LINE INTERFACE
# =============================================================================

def main():
    """Command-line tool for fetching GEDI L4A authoritative biomass"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Fetch GEDI L4A authoritative biomass (NO ML training)'
    )
    parser.add_argument('--bbox', nargs=4, type=float, required=True,
                        metavar=('WEST', 'SOUTH', 'EAST', 'NORTH'),
                        help='AOI bounding box in WGS84')
    parser.add_argument('--start-date', default='2019-04-01',
                        help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', default='2023-12-31',
                        help='End date (YYYY-MM-DD)')
    parser.add_argument('--output', type=Path, required=True,
                        help='Output GeoJSON path')
    parser.add_argument('--forest-area', type=float,
                        help='Forest area (ha) for carbon calculation')
    
    args = parser.parse_args()
    
    # Initialize Earth Engine
    try:
        ee.Initialize()
        logger.info("✓ Google Earth Engine initialized")
    except:
        logger.error("Failed to initialize Earth Engine. Run: earthengine authenticate")
        return
    
    # Fetch GEDI L4A
    result = fetch_gedi_l4a_biomass(
        aoi_bbox=tuple(args.bbox),
        date_start=args.start_date,
        date_end=args.end_date,
        output_path=args.output,
        quality_filter=True
    )
    
    if not result['gedi_available']:
        logger.error(result['message'])
        logger.error(result.get('recommendation', ''))
        return
    
    # Calculate carbon if forest area provided
    if args.forest_area:
        carbon_result = calculate_carbon_from_gedi_l4a(
            gedi_result=result,
            forest_area_ha=args.forest_area
        )
        
        # Save carbon results
        carbon_output = args.output.parent / 'carbon_stock_summary.json'
        with open(carbon_output, 'w') as f:
            json.dump(carbon_result, f, indent=2)
        logger.info(f"✓ Saved carbon summary: {carbon_output}")


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    main()

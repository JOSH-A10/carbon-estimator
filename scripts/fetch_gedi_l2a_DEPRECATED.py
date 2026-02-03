"""
GEDI L2A Data Fetch Module
===========================

Fetches GEDI canopy height data (rh98) as point validation data.
Does NOT rasterize - maintains as vector points for calibration.

GEDI = Global Ecosystem Dynamics Investigation
- Spaceborne LiDAR on ISS
- 25m footprint
- Canopy height accuracy: ±2-3m
"""

import ee
import json
import logging
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def initialize_gee():
    """Initialize Google Earth Engine"""
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    project_id = os.getenv('GEE_PROJECT')
    
    try:
        if project_id:
            ee.Initialize(project=project_id)
            logger.info(f"Earth Engine initialized successfully (project: {project_id})")
        else:
            ee.Initialize()
            logger.info("Earth Engine initialized successfully")
    except Exception as e:
        logger.error(f"Earth Engine initialization failed: {e}")
        raise


def fetch_gedi_points(
    aoi_geojson: Dict,
    date_start: str = '2019-04-01',
    date_end: str = '2023-12-31',
    quality_flag: int = 1,
    sensitivity_threshold: float = 0.98,
    output_path: Optional[Path] = None,
    auto_expand_aoi: bool = True,
    buffer_km: float = 2.5
) -> Dict:
    """
    Fetch GEDI L2A canopy height points within AOI.
    
    Args:
        aoi_geojson: GeoJSON polygon defining area of interest
        date_start: Start date (GEDI operational from 2019-04-01)
        date_end: End date
        quality_flag: Quality filter (1 = good)
        sensitivity_threshold: Minimum sensitivity (0.98 recommended)
        output_path: Where to save GeoJSON of GEDI points
        auto_expand_aoi: If True, automatically expand small AOIs for adequate GEDI coverage
        buffer_km: Buffer distance in km when expanding AOI (default: 2.5km = ~5km x 5km region)
    
    Returns:
        Dictionary with GEDI points and metadata
    """
    logger.info("="*70)
    logger.info("GEDI L2A DATA FETCH")
    logger.info("="*70)
    
    # Convert AOI to Earth Engine geometry
    # Handle both FeatureCollection and raw geometry
    if aoi_geojson.get('type') == 'FeatureCollection':
        aoi = ee.Geometry(aoi_geojson['features'][0]['geometry'])
    else:
        aoi = ee.Geometry(aoi_geojson)
    
    # Check AOI size and expand if too small for GEDI coverage
    aoi_area_m2 = aoi.area().getInfo()
    aoi_area_km2 = aoi_area_m2 / 1e6
    logger.info(f"Original AOI area: {aoi_area_km2:.2f} km²")
    
    original_aoi = aoi  # Keep original for metadata
    expanded = False
    
    if auto_expand_aoi and aoi_area_km2 < 10:  # Less than 10 km²
        logger.info(f"⚠️  AOI too small for adequate GEDI coverage (< 10 km²)")
        logger.info(f"📍 Expanding AOI by {buffer_km} km buffer for calibration data...")
        
        # Buffer AOI (convert km to degrees approximately: 1 km ≈ 0.009° at equator)
        buffer_degrees = buffer_km * 0.009
        aoi = aoi.buffer(buffer_degrees * 111000)  # Convert to meters
        
        expanded_area_m2 = aoi.area().getInfo()
        expanded_area_km2 = expanded_area_m2 / 1e6
        logger.info(f"✓ Expanded AOI area: {expanded_area_km2:.2f} km²")
        logger.info(f"💡 GEDI points from expanded region will train model for your plantation")
        expanded = True
    
    # Load GEDI L2A dataset
    gedi = ee.ImageCollection('LARSE/GEDI/GEDI02_A_002_MONTHLY')
    
    # Filter GEDI data
    logger.info(f"Filtering GEDI data: {date_start} to {date_end}")
    logger.info(f"Quality flag: {quality_flag}, Sensitivity: >={sensitivity_threshold}")
    
    gedi_filtered = (gedi
        .filterBounds(aoi)
        .filterDate(date_start, date_end)
        .select(['rh98', 'rh95', 'quality_flag', 'sensitivity'])
    )
    
    # Convert to feature collection and apply quality filters
    def process_gedi_image(img):
        """Extract valid GEDI shots as features"""
        # Quality mask
        quality_mask = img.select('quality_flag').eq(quality_flag)
        sensitivity_mask = img.select('sensitivity').gte(sensitivity_threshold)
        valid_mask = quality_mask.And(sensitivity_mask)
        
        # Mask and sample
        img_masked = img.updateMask(valid_mask)
        
        # Convert to vectors at native resolution
        vectors = img_masked.sample(
            region=aoi,
            scale=25,  # GEDI footprint ~25m
            geometries=True
        )
        
        return vectors
    
    # Process all GEDI images
    gedi_points = gedi_filtered.map(process_gedi_image).flatten()
    
    # Get count
    try:
        count = gedi_points.size().getInfo()
        logger.info(f"✓ Found {count} valid GEDI shots in search area")
        if expanded:
            logger.info(f"   (Expanded from {aoi_area_km2:.2f} km² to {expanded_area_km2:.2f} km²)")
    except:
        count = 0
        logger.warning("⚠️  No GEDI data found in AOI")
    
    if count == 0:
        return {
            'status': 'no_data',
            'count': 0,
            'message': 'No GEDI shots found even in expanded AOI. Height estimation NOT POSSIBLE without GEDI/FIA ground truth.',
            'gedi_available': False,
            'aoi_expanded': expanded,
            'recommendation': 'Use FIA plots or field measurements for structural metrics. Sentinel-1 SAR cannot estimate height without calibration.'
        }
    
    # Extract features
    logger.info("Extracting GEDI point data...")
    
    try:
        # Get feature list (limit to 5000 points to avoid timeout)
        features_list = gedi_points.limit(5000).getInfo()['features']
        
        # Parse features
        gedi_data = {
            'type': 'FeatureCollection',
            'features': [],
            'metadata': {
                'count': len(features_list),
                'date_range': [date_start, date_end],
                'quality_flag': quality_flag,
                'sensitivity_threshold': sensitivity_threshold,
                'aoi_original_area_km2': aoi_area_km2,
                'aoi_expanded': expanded,
                'aoi_expanded_area_km2': expanded_area_km2 if expanded else aoi_area_km2,
                'buffer_km': buffer_km if expanded else 0,
                'fetched_at': datetime.utcnow().isoformat(),
                'note': 'GEDI points from expanded region used for calibration training' if expanded else 'GEDI points from original AOI'
            }
        }
        
        for feat in features_list:
            props = feat['properties']
            geom = feat['geometry']
            
            # Extract key attributes
            gedi_data['features'].append({
                'type': 'Feature',
                'geometry': geom,
                'properties': {
                    'rh98': props.get('rh98'),  # 98th percentile height (canopy top)
                    'rh95': props.get('rh95'),  # 95th percentile (backup)
                    'quality_flag': props.get('quality_flag'),
                    'sensitivity': props.get('sensitivity'),
                    'longitude': geom['coordinates'][0],
                    'latitude': geom['coordinates'][1]
                }
            })
        
        logger.info(f"✓ Extracted {len(gedi_data['features'])} GEDI points")
        
        # Statistics
        heights = [f['properties']['rh98'] for f in gedi_data['features'] 
                   if f['properties']['rh98'] is not None]
        
        if heights:
            import numpy as np
            logger.info(f"Height statistics:")
            logger.info(f"  Min: {np.min(heights):.1f} m")
            logger.info(f"  Mean: {np.mean(heights):.1f} m")
            logger.info(f"  Max: {np.max(heights):.1f} m")
            logger.info(f"  Std: {np.std(heights):.1f} m")
        
        # Save to file
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w') as f:
                json.dump(gedi_data, f, indent=2)
            
            logger.info(f"✓ Saved GEDI points: {output_path}")
        
        gedi_data['status'] = 'success'
        gedi_data['gedi_available'] = True
        
        return gedi_data
    
    except Exception as e:
        logger.error(f"Failed to extract GEDI data: {e}")
        return {
            'status': 'error',
            'count': 0,
            'error': str(e),
            'gedi_available': False
        }


def main():
    """Example usage"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Fetch GEDI L2A canopy height points for AOI'
    )
    parser.add_argument('--aoi', type=str, required=True,
                       help='Path to AOI GeoJSON file')
    parser.add_argument('--output', type=str, required=True,
                       help='Output path for GEDI points GeoJSON')
    parser.add_argument('--start-date', type=str, default='2019-04-01',
                       help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, default='2023-12-31',
                       help='End date (YYYY-MM-DD)')
    parser.add_argument('--no-auto-expand', action='store_true',
                       help='Disable automatic AOI expansion for small areas')
    parser.add_argument('--buffer-km', type=float, default=2.5,
                       help='Buffer distance in km when expanding AOI (default: 2.5)')
    
    args = parser.parse_args()
    
    # Load AOI
    with open(args.aoi, 'r') as f:
        aoi_geojson = json.load(f)
    
    # Initialize GEE
    initialize_gee()
    
    # Fetch GEDI
    result = fetch_gedi_points(
        aoi_geojson=aoi_geojson,
        date_start=args.start_date,
        date_end=args.end_date,
        output_path=Path(args.output),
        auto_expand_aoi=not args.no_auto_expand,
        buffer_km=args.buffer_km
    )
    
    if result['gedi_available']:
        logger.info("="*70)
        logger.info("✓ GEDI fetch complete")
        logger.info(f"  {result['metadata']['count']} points available for calibration")
        if result['metadata'].get('aoi_expanded'):
            logger.info(f"  💡 AOI expanded from {result['metadata']['aoi_original_area_km2']:.2f} km² to {result['metadata']['aoi_expanded_area_km2']:.2f} km²")
            logger.info(f"  📍 Use these points to train height model for your plantation")
        logger.info("="*70)
    else:
        logger.warning("="*70)
        logger.warning("⚠️  No GEDI data available")
        logger.warning("  Height estimation NOT POSSIBLE without GEDI/FIA ground truth")
        logger.warning("  Sentinel-1 SAR cannot estimate height without field calibration")
        logger.warning("  Recommendation: Use FIA plots or conduct field measurements")
        logger.warning("="*70)


if __name__ == '__main__':
    main()

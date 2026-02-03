"""
Fetch Sentinel-2 and Sentinel-1 data matching the expanded GEDI AOI

This script reads the GEDI points extent and fetches Sentinel data
to cover the same area, enabling GEDI calibration.
"""

import json
import logging
from pathlib import Path
import argparse

import ee
import numpy as np
import rasterio
from rasterio.transform import from_bounds
from dotenv import load_dotenv
import os

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def initialize_gee():
    """Initialize Google Earth Engine"""
    load_dotenv()
    project_id = os.getenv('GEE_PROJECT')
    
    try:
        if project_id:
            ee.Initialize(project=project_id)
            logger.info(f"✓ Earth Engine initialized (project: {project_id})")
        else:
            ee.Initialize()
            logger.info("✓ Earth Engine initialized")
    except Exception as e:
        logger.error(f"❌ Earth Engine initialization failed: {e}")
        raise


def get_gedi_extent(gedi_geojson_path):
    """Extract bounding box from GEDI points"""
    with open(gedi_geojson_path, 'r') as f:
        gedi_data = json.load(f)
    
    lons = [f['properties']['longitude'] for f in gedi_data['features']]
    lats = [f['properties']['latitude'] for f in gedi_data['features']]
    
    # Add small buffer (0.01 degrees ~ 1km)
    buffer = 0.01
    bounds = {
        'west': min(lons) - buffer,
        'east': max(lons) + buffer,
        'south': min(lats) - buffer,
        'north': max(lats) + buffer
    }
    
    logger.info(f"GEDI extent: {bounds['west']:.4f} to {bounds['east']:.4f} E, "
                f"{bounds['south']:.4f} to {bounds['north']:.4f} N")
    
    area_km2 = (bounds['east'] - bounds['west']) * 111 * (bounds['north'] - bounds['south']) * 111
    logger.info(f"Area: ~{area_km2:.1f} km²")
    
    return bounds


def fetch_sentinel2_for_gedi(bounds, start_date, end_date, output_path):
    """Fetch Sentinel-2 composite for GEDI AOI and download directly"""
    logger.info("Fetching Sentinel-2...")
    
    aoi = ee.Geometry.Rectangle([bounds['west'], bounds['south'], 
                                   bounds['east'], bounds['north']])
    
    # Sentinel-2 collection
    s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
          .filterBounds(aoi)
          .filterDate(start_date, end_date)
          .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20)))
    
    count = s2.size().getInfo()
    logger.info(f"  Found {count} Sentinel-2 images")
    
    def mask_s2_clouds(image):
        qa = image.select('QA60')
        cloud_bit_mask = 1 << 10
        cirrus_bit_mask = 1 << 11
        mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(
               qa.bitwiseAnd(cirrus_bit_mask).eq(0))
        return image.updateMask(mask).divide(10000)
    
    s2_masked = s2.map(mask_s2_clouds)
    s2_composite = s2_masked.median()
    
    # Calculate indices
    ndvi = s2_composite.normalizedDifference(['B8', 'B4']).rename('NDVI')
    evi = s2_composite.expression(
        '2.5 * ((NIR - RED) / (NIR + 6 * RED - 7.5 * BLUE + 1))',
        {'NIR': s2_composite.select('B8'),
         'RED': s2_composite.select('B4'),
         'BLUE': s2_composite.select('B2')}
    ).rename('EVI')
    ndmi = s2_composite.normalizedDifference(['B8', 'B11']).rename('NDMI')
    
    s2_output = ee.Image.cat([ndvi, evi, ndmi])
    
    # Download directly using numpy
    logger.info("Downloading Sentinel-2 composite (this may take a few minutes)...")
    
    # Get data as numpy array
    try:
        # Use getDownloadURL for larger areas
        url = s2_output.getDownloadURL({
            'region': aoi,
            'scale': 10,
            'crs': 'EPSG:4326',
            'format': 'GEO_TIFF'
        })
        
        logger.info("  Downloading from GEE...")
        import requests
        import zipfile
        import io
        
        response = requests.get(url)
        
        if response.status_code == 200:
            # Handle zip file
            with zipfile.ZipFile(io.BytesIO(response.content)) as z:
                # Get the tif file (usually the first one)
                tif_name = [name for name in z.namelist() if name.endswith('.tif')][0]
                
                # Extract and save
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'wb') as f:
                    f.write(z.read(tif_name))
            
            logger.info(f"✓ Sentinel-2 saved: {output_path}")
            
            # Check dimensions
            with rasterio.open(output_path) as src:
                logger.info(f"  Shape: {src.height} x {src.width} pixels")
                logger.info(f"  Bands: {src.descriptions}")
            
            return True
        else:
            raise Exception(f"Download failed with status {response.status_code}")
        
    except Exception as e:
        logger.error(f"❌ Direct download failed: {e}")
        logger.info("Falling back to export task method...")
        
        task = ee.batch.Export.image.toDrive(
            image=s2_output.toFloat(),
            description='S2_GEDI_AOI',
            folder='carbon_estimator_gedi',
            fileNamePrefix='sentinel2_gedi_aoi',
            region=aoi,
            scale=10,
            crs='EPSG:4326',
            maxPixels=1e13
        )
        task.start()
        logger.info(f"✓ Export task started: {task.id}")
        return False


def fetch_sentinel1_for_gedi(bounds, start_date, end_date, output_path):
    """Fetch Sentinel-1 composite for GEDI AOI and download directly"""
    logger.info("Fetching Sentinel-1...")
    
    aoi = ee.Geometry.Rectangle([bounds['west'], bounds['south'], 
                                   bounds['east'], bounds['north']])
    
    # Sentinel-1 collection
    s1 = (ee.ImageCollection('COPERNICUS/S1_GRD')
          .filterBounds(aoi)
          .filterDate(start_date, end_date)
          .filter(ee.Filter.eq('instrumentMode', 'IW'))
          .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
          .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
          .select(['VV', 'VH']))
    
    count = s1.size().getInfo()
    logger.info(f"  Found {count} Sentinel-1 images")
    
    s1_composite = s1.median()
    
    # Download directly
    logger.info("Downloading Sentinel-1 composite (this may take a few minutes)...")
    
    try:
        # Use getDownloadURL for larger areas
        url = s1_composite.getDownloadURL({
            'region': aoi,
            'scale': 10,
            'crs': 'EPSG:4326',
            'format': 'GEO_TIFF'
        })
        
        logger.info("  Downloading from GEE...")
        import requests
        import zipfile
        import io
        
        response = requests.get(url)
        
        if response.status_code == 200:
            # Handle zip file
            with zipfile.ZipFile(io.BytesIO(response.content)) as z:
                # Get the tif file
                tif_name = [name for name in z.namelist() if name.endswith('.tif')][0]
                
                # Extract and save
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'wb') as f:
                    f.write(z.read(tif_name))
            
            logger.info(f"✓ Sentinel-1 saved: {output_path}")
            
            # Check dimensions
            with rasterio.open(output_path) as src:
                logger.info(f"  Shape: {src.height} x {src.width} pixels")
                logger.info(f"  Bands: {src.descriptions}")
            
            return True
        else:
            raise Exception(f"Download failed with status {response.status_code}")
        
    except Exception as e:
        logger.error(f"❌ Direct download failed: {e}")
        logger.info("Falling back to export task method...")
        
        task = ee.batch.Export.image.toDrive(
            image=s1_composite.toFloat(),
            description='S1_GEDI_AOI',
            folder='carbon_estimator_gedi',
            fileNamePrefix='sentinel1_gedi_aoi',
            region=aoi,
            scale=10,
            crs='EPSG:4326',
            maxPixels=1e13
        )
        task.start()
        logger.info(f"✓ Export task started: {task.id}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Fetch Sentinel data for GEDI calibration AOI'
    )
    parser.add_argument('--gedi-points', type=Path, required=True,
                       help='Path to GEDI points GeoJSON')
    parser.add_argument('--start-date', type=str, default='2023-01-01',
                       help='Start date for Sentinel data')
    parser.add_argument('--end-date', type=str, default='2024-12-31',
                       help='End date for Sentinel data')
    parser.add_argument('--s2-output', type=Path, 
                       default=Path('data/processed/sentinel2_gedi_aoi.tif'),
                       help='Output path for Sentinel-2 composite')
    parser.add_argument('--s1-output', type=Path,
                       default=Path('data/processed/sentinel1_gedi_aoi.tif'),
                       help='Output path for Sentinel-1 composite')
    
    args = parser.parse_args()
    
    if not args.gedi_points.exists():
        logger.error(f"GEDI points file not found: {args.gedi_points}")
        return 1
    
    # Initialize GEE
    initialize_gee()
    
    # Get GEDI extent
    logger.info("="*70)
    logger.info("FETCH SENTINEL DATA FOR GEDI CALIBRATION")
    logger.info("="*70)
    bounds = get_gedi_extent(args.gedi_points)
    
    # Fetch Sentinel-2
    logger.info("")
    s2_success = fetch_sentinel2_for_gedi(bounds, args.start_date, args.end_date, args.s2_output)
    
    # Fetch Sentinel-1
    logger.info("")
    s1_success = fetch_sentinel1_for_gedi(bounds, args.start_date, args.end_date, args.s1_output)
    
    logger.info("")
    logger.info("="*70)
    
    if s2_success and s1_success:
        logger.info("✓ SENTINEL DATA DOWNLOADED SUCCESSFULLY")
        logger.info("="*70)
        logger.info("Files created:")
        logger.info(f"  - {args.s2_output}")
        logger.info(f"  - {args.s1_output}")
        logger.info("")
        logger.info("Next: Run GEDI calibration:")
        logger.info("  python scripts/plantation_carbon_estimation.py \\")
        logger.info(f"    --s2 {args.s2_output} \\")
        logger.info(f"    --s1 {args.s1_output} \\")
        logger.info("    --gedi-points data/gedi/gedi_points.geojson \\")
        logger.info("    --use-gedi \\")
        logger.info("    --species rubber --area 2.9 --trees 300 \\")
        logger.info("    --output results/carbon_gedi_calibrated.json")
    else:
        logger.info("EXPORT TASKS SUBMITTED (manual download required)")
        logger.info("="*70)
        logger.info("Next steps:")
        logger.info("1. Open: https://code.earthengine.google.com/tasks")
        logger.info("2. Click 'RUN' on export tasks")
        logger.info("3. Download from Google Drive folder: carbon_estimator_gedi/")
        logger.info("4. Place files in data/processed/")
        logger.info("5. Run calibration (see command above)")
    
    logger.info("="*70)


if __name__ == '__main__':
    main()

"""
Download files from Google Drive using Earth Engine credentials

This downloads the Sentinel composites that were exported by GEE.
"""

import os
import requests
from pathlib import Path
import logging
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
import ee

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def download_from_drive_via_gee():
    """
    Download files using GEE's getDownloadURL which accesses the exports
    """
    logger.info("Initializing Earth Engine...")
    from dotenv import load_dotenv
    load_dotenv()
    
    project_id = os.getenv('GEE_PROJECT')
    ee.Initialize(project=project_id)
    
    logger.info("✓ Connected to GEE")
    logger.info("\nNote: GEE exports go to Google Drive.")
    logger.info("Files are in folder: carbon_estimator_gedi/")
    logger.info("  - sentinel2_gedi_aoi.tif")
    logger.info("  - sentinel1_gedi_aoi.tif")
    logger.info("\nTo download, please:")
    logger.info("1. Go to: https://drive.google.com/")
    logger.info("2. Find folder: carbon_estimator_gedi")
    logger.info("3. Download both .tif files")
    logger.info("4. Move to: D:/Project-final/carbon-estimator/data/processed/")
    logger.info("\nOr use Google Drive desktop client to sync the folder.")
    
    # Check if files already exist locally
    s2_path = Path('data/processed/sentinel2_gedi_aoi.tif')
    s1_path = Path('data/processed/sentinel1_gedi_aoi.tif')
    
    if s2_path.exists() and s1_path.exists():
        logger.info("\n✓ Files already exist locally!")
        logger.info(f"  - {s2_path}")
        logger.info(f"  - {s1_path}")
        
        # Verify they're valid
        try:
            import rasterio
            with rasterio.open(s2_path) as src:
                if src.width > 1 and src.height > 1:
                    logger.info(f"\n✓ Sentinel-2: {src.height} x {src.width} pixels, {src.count} bands")
                else:
                    logger.warning("⚠️ Sentinel-2 file seems invalid (1x1 pixels)")
                    return False
            
            with rasterio.open(s1_path) as src:
                if src.width > 1 and src.height > 1:
                    logger.info(f"✓ Sentinel-1: {src.height} x {src.width} pixels, {src.count} bands")
                else:
                    logger.warning("⚠️ Sentinel-1 file seems invalid (1x1 pixels)")
                    return False
            
            logger.info("\n✓ Files are valid! Ready for GEDI calibration.")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error validating files: {e}")
            return False
    else:
        logger.info("\n⚠️ Files not found locally. Please download from Google Drive.")
        return False


if __name__ == '__main__':
    success = download_from_drive_via_gee()
    
    if success:
        print("\n" + "="*70)
        print("✓ READY FOR GEDI CALIBRATION")
        print("="*70)
        print("\nRun:")
        print("  python scripts/plantation_carbon_estimation.py \\")
        print("    --s2 data/processed/sentinel2_gedi_aoi.tif \\")
        print("    --s1 data/processed/sentinel1_gedi_aoi.tif \\")
        print("    --gedi-points data/gedi/gedi_points.geojson \\")
        print("    --use-gedi \\")
        print("    --species rubber --area 2.9 --trees 300 \\")
        print("    --output results/carbon_gedi_calibrated.json")
        print("="*70)
    else:
        print("\n" + "="*70)
        print("MANUAL DOWNLOAD REQUIRED")
        print("="*70)
        print("1. Open: https://drive.google.com/")
        print("2. Navigate to folder: carbon_estimator_gedi")
        print("3. Download files:")
        print("   - sentinel2_gedi_aoi.tif")
        print("   - sentinel1_gedi_aoi.tif")
        print("4. Move to: data/processed/")
        print("5. Re-run this script to verify")
        print("="*70)

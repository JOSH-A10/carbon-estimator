"""
Automated Google Earth Engine Data Downloader

Extracts Sentinel-2, Sentinel-1, and GEDI data for a given AOI.
Uses the Earth Engine Python API to automatically download all required data.

Usage:
    python scripts/download_gee_data.py --aoi data/raw/FUSED_AOI_2023_2024.tif
    python scripts/download_gee_data.py --bbox 76.811 9.465 76.813 9.467
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import argparse
import logging
from datetime import datetime, timedelta
import json
import time
import ee
import rasterio
from rasterio.warp import transform_bounds
import pandas as pd
import geopandas as gpd
from shapely.geometry import box, Point
import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class GEEDataDownloader:
    """Automated GEE data extraction"""
    
    def __init__(self, aoi_bbox: tuple, start_date: str, end_date: str, output_dir: Path):
        """
        Initialize downloader
        
        Args:
            aoi_bbox: (west, south, east, north) in WGS84
            start_date: Start date 'YYYY-MM-DD'
            end_date: End date 'YYYY-MM-DD'
            output_dir: Output directory for downloads
        """
        # Initialize Earth Engine FIRST
        try:
            ee.Initialize(project='heroic-bliss-472519-f7')
            logger.info("✓ Google Earth Engine initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Earth Engine: {e}")
            raise
        
        self.aoi_bbox = aoi_bbox
        self.aoi_geometry = ee.Geometry.Rectangle(list(aoi_bbox))
        self.start_date = start_date
        self.end_date = end_date
        self.output_dir = Path(output_dir)
        
        # Create output directories
        self.s2_dir = self.output_dir / "sentinel2"
        self.s1_dir = self.output_dir / "sentinel1"
        self.gedi_dir = self.output_dir / "gedi"
        
        for dir_path in [self.s2_dir, self.s1_dir, self.gedi_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
    
    def mask_s2_clouds(self, image):
        """Mask clouds using SCL band"""
        scl = image.select('SCL')
        # Keep only vegetation (4), bare soil (5), water (6), and unclassified (7)
        # Mask out clouds (8,9), cirrus (10), snow (11)
        mask = scl.lte(7)
        return image.updateMask(mask)
    
    def add_s2_indices(self, image):
        """Add vegetation indices to Sentinel-2 image"""
        # NDVI
        ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI').toFloat()
        
        # EVI
        evi = image.expression(
            '2.5 * ((NIR - RED) / (NIR + 6 * RED - 7.5 * BLUE + 1))',
            {
                'NIR': image.select('B8'),
                'RED': image.select('B4'),
                'BLUE': image.select('B2')
            }
        ).rename('EVI').toFloat()
        
        # NDRE
        ndre = image.normalizedDifference(['B8', 'B5']).rename('NDRE').toFloat()
        
        # GNDVI
        gndvi = image.normalizedDifference(['B8', 'B3']).rename('GNDVI').toFloat()
        
        # SAVI (L=0.5)
        savi = image.expression(
            '1.5 * ((NIR - RED) / (NIR + RED + 0.5))',
            {
                'NIR': image.select('B8'),
                'RED': image.select('B4')
            }
        ).rename('SAVI').toFloat()
        
        # MSI
        msi = image.select('B11').divide(image.select('B8')).rename('MSI').toFloat()
        
        # NDWI
        ndwi = image.normalizedDifference(['B8', 'B11']).rename('NDWI').toFloat()
        
        return image.addBands([ndvi, evi, ndre, gndvi, savi, msi, ndwi])
    
    def download_sentinel2(self):
        """Download Sentinel-2 data"""
        logger.info("\n" + "="*70)
        logger.info("DOWNLOADING SENTINEL-2 DATA")
        logger.info("="*70)
        
        # Load Sentinel-2 L2A collection
        s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED') \
            .filterBounds(self.aoi_geometry) \
            .filterDate(self.start_date, self.end_date) \
            .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20)) \
            .map(self.mask_s2_clouds) \
            .map(self.add_s2_indices)
        
        # Get collection info
        count = s2.size().getInfo()
        logger.info(f"Found {count} Sentinel-2 images")
        
        if count == 0:
            logger.warning("No Sentinel-2 images found for this AOI and date range")
            return
        
        # Create monthly composites
        months = pd.date_range(start=self.start_date, end=self.end_date, freq='MS')
        
        for month in months:
            month_start = month.strftime('%Y-%m-%d')
            month_end = (month + pd.DateOffset(months=1)).strftime('%Y-%m-%d')
            
            monthly_collection = s2.filterDate(month_start, month_end)
            
            # Check if any images exist for this month
            count = monthly_collection.size().getInfo()
            if count == 0:
                logger.warning(f"  ⚠ No images for {month.strftime('%Y-%m')} - skipping")
                continue
            
            monthly = monthly_collection.median()
            
            # Select bands for export (cast to Float32)
            bands_to_export = ['B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B8A', 'B11', 'B12']
            indices_to_export = ['NDVI', 'EVI', 'NDRE', 'GNDVI', 'SAVI', 'MSI', 'NDWI']
            
            # Export bands - cast all to Float32
            bands_image = monthly.select(bands_to_export).toFloat()
            bands_filename = f"sentinel2_bands_{month.strftime('%Y%m')}"
            self._export_to_drive(bands_image, bands_filename, 10)
            
            # Export indices - already Float32 from add_s2_indices
            indices_image = monthly.select(indices_to_export)
            indices_filename = f"sentinel2_indices_{month.strftime('%Y%m')}"
            self._export_to_drive(indices_image, indices_filename, 10)
            
            logger.info(f"  ✓ Queued export for {month.strftime('%Y-%m')}")
        
        # Save metadata
        metadata = {
            'source': 'COPERNICUS/S2_SR_HARMONIZED',
            'date_range': [self.start_date, self.end_date],
            'aoi_bbox': self.aoi_bbox,
            'cloud_threshold': 20,
            'bands': bands_to_export,
            'indices': indices_to_export,
            'resolution_m': 10
        }
        
        with open(self.s2_dir / 'sentinel2_metadata.json', 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def add_s1_features(self, image):
        """REMOVED: SAR-derived features restricted for USA GEDI/FIA workflows.
        
        Sentinel-1 SAR backscatter is not a reliable estimator of biomass or
        canopy height without field calibration. Use GEDI/FIA for structure.
        
        Keeping only VV and VH backscatter in dB for disturbance detection.
        """
        # No derived features - VV and VH dB only
        return image
    
    def download_sentinel1(self):
        """Download Sentinel-1 data"""
        logger.info("\n" + "="*70)
        logger.info("DOWNLOADING SENTINEL-1 DATA")
        logger.info("="*70)
        
        # Load Sentinel-1 GRD collection
        s1 = ee.ImageCollection('COPERNICUS/S1_GRD') \
            .filterBounds(self.aoi_geometry) \
            .filterDate(self.start_date, self.end_date) \
            .filter(ee.Filter.eq('instrumentMode', 'IW')) \
            .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV')) \
            .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH')) \
            .filter(ee.Filter.eq('orbitProperties_pass', 'DESCENDING')) \
            .select(['VV', 'VH', 'angle'])
        
        count = s1.size().getInfo()
        logger.info(f"Found {count} Sentinel-1 images")
        
        if count == 0:
            logger.warning("No Sentinel-1 images found for this AOI and date range")
            return
        
        # Create monthly composites
        months = pd.date_range(start=self.start_date, end=self.end_date, freq='MS')
        
        for month in months:
            month_start = month.strftime('%Y-%m-%d')
            month_end = (month + pd.DateOffset(months=1)).strftime('%Y-%m-%d')
            
            monthly_collection = s1.filterDate(month_start, month_end)
            
            # Check if any images exist for this month
            count = monthly_collection.size().getInfo()
            if count == 0:
                logger.warning(f"  ⚠ No images for {month.strftime('%Y-%m')} - skipping")
                continue
            
            monthly = monthly_collection.median()
            
            # Cast base bands to Float32
            monthly = monthly.toFloat()
            
            # Add derived features
            monthly_features = self.add_s1_features(monthly)
            
            filename = f"sentinel1_{month.strftime('%Y%m')}"
            self._export_to_drive(monthly_features, filename, 10)
            
            logger.info(f"  ✓ Queued export for {month.strftime('%Y-%m')}")
        
        # Save metadata
        metadata = {
            'source': 'COPERNICUS/S1_GRD',
            'date_range': [self.start_date, self.end_date],
            'aoi_bbox': self.aoi_bbox,
            'polarizations': ['VV', 'VH'],
            'resolution_m': 10
        }
        
        with open(self.s1_dir / 'sentinel1_metadata.json', 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def download_gedi(self):
        """Download GEDI canopy height data"""
        logger.info("\n" + "="*70)
        logger.info("DOWNLOADING GEDI DATA")
        logger.info("="*70)
        
        # Load GEDI L2A collection
        gedi = ee.FeatureCollection('LARSE/GEDI/GEDI02_A_002_MONTHLY') \
            .filterBounds(self.aoi_geometry) \
            .filterDate('2019-04-01', self.end_date) \
            .filter(ee.Filter.gt('sensitivity', 0.98)) \
            .filter(ee.Filter.eq('quality_flag', 1)) \
            .filter(ee.Filter.lt('solar_elevation', 90))
        
        count = gedi.size().getInfo()
        logger.info(f"Found {count} GEDI footprints")
        
        if count == 0:
            logger.warning("No GEDI data found for this AOI")
            return
        
        # Select relevant properties
        gedi_data = gedi.select(
            ['rh98', 'rh95', 'rh75', 'rh50', 'rh25', 'sensitivity', 'quality_flag'],
            ['height_rh98', 'height_rh95', 'height_rh75', 'height_rh50', 'height_rh25', 'sensitivity', 'quality']
        )
        
        # Convert to list and download
        logger.info("Extracting GEDI footprints (this may take a moment)...")
        gedi_list = gedi_data.getInfo()
        
        # Convert to DataFrame
        records = []
        for feature in gedi_list['features']:
            props = feature['properties']
            geom = feature['geometry']['coordinates']
            
            records.append({
                'longitude': geom[0],
                'latitude': geom[1],
                'rh98': props.get('height_rh98'),
                'rh95': props.get('height_rh95'),
                'rh75': props.get('height_rh75'),
                'rh50': props.get('height_rh50'),
                'rh25': props.get('height_rh25'),
                'sensitivity': props.get('sensitivity'),
                'quality': props.get('quality')
            })
        
        df = pd.DataFrame(records)
        
        # Save as CSV
        csv_path = self.gedi_dir / 'gedi_shots.csv'
        df.to_csv(csv_path, index=False)
        logger.info(f"  ✓ Saved {len(df)} GEDI footprints to {csv_path}")
        
        # Save as GeoJSON
        gdf = gpd.GeoDataFrame(
            df,
            geometry=gpd.points_from_xy(df.longitude, df.latitude),
            crs='EPSG:4326'
        )
        geojson_path = self.gedi_dir / 'gedi_shots.geojson'
        gdf.to_file(geojson_path, driver='GeoJSON')
        logger.info(f"  ✓ Saved GeoJSON to {geojson_path}")
        
        # Statistics
        logger.info(f"\n  GEDI Statistics:")
        logger.info(f"    Height (RH98) range: {df['rh98'].min():.2f} - {df['rh98'].max():.2f} m")
        logger.info(f"    Mean height: {df['rh98'].mean():.2f} m")
        logger.info(f"    Std dev: {df['rh98'].std():.2f} m")
    
    def _export_to_drive(self, image, description, scale):
        """Helper to export image to Google Drive"""
        task = ee.batch.Export.image.toDrive(
            image=image,
            description=description,
            folder='carbon_estimator',
            region=self.aoi_geometry,
            scale=scale,
            crs='EPSG:4326',
            maxPixels=1e13
        )
        task.start()
        logger.info(f"    Export task started: {description}")
    
    def download_all(self):
        """Download all datasets"""
        logger.info("\n" + "="*70)
        logger.info("AUTOMATED GEE DATA DOWNLOAD")
        logger.info("="*70)
        logger.info(f"AOI: {self.aoi_bbox}")
        logger.info(f"Date range: {self.start_date} to {self.end_date}")
        logger.info(f"Output: {self.output_dir}")
        
        # Download Sentinel-2
        try:
            self.download_sentinel2()
        except Exception as e:
            logger.error(f"Sentinel-2 download failed: {e}")
        
        # Download Sentinel-1
        try:
            self.download_sentinel1()
        except Exception as e:
            logger.error(f"Sentinel-1 download failed: {e}")
        
        # Download GEDI
        try:
            self.download_gedi()
        except Exception as e:
            logger.error(f"GEDI download failed: {e}")
        
        logger.info("\n" + "="*70)
        logger.info("✓ DOWNLOAD TASKS QUEUED")
        logger.info("="*70)
        logger.info("\nIMPORTANT:")
        logger.info("  1. Sentinel-2 and Sentinel-1 exports are queued in Google Earth Engine")
        logger.info("  2. Go to: https://code.earthengine.google.com/tasks")
        logger.info("  3. Click 'RUN' on each task to start the export")
        logger.info("  4. Files will be saved to Google Drive folder: carbon_estimator/")
        logger.info("  5. Download them and place in:")
        logger.info(f"     - {self.s2_dir}/")
        logger.info(f"     - {self.s1_dir}/")
        logger.info(f"  6. GEDI data is already downloaded to: {self.gedi_dir}/")
        logger.info("\nTip: You can monitor tasks at https://code.earthengine.google.com/tasks")


def extract_bbox_from_raster(raster_path: str) -> tuple:
    """Extract WGS84 bbox from raster file"""
    with rasterio.open(raster_path) as src:
        bounds = src.bounds
        native_crs = src.crs
        
        if native_crs.to_epsg() != 4326:
            wgs84_bounds = transform_bounds(
                native_crs,
                'EPSG:4326',
                bounds.left,
                bounds.bottom,
                bounds.right,
                bounds.top
            )
            return wgs84_bounds
        else:
            return (bounds.left, bounds.bottom, bounds.right, bounds.top)


def main():
    parser = argparse.ArgumentParser(
        description="Automatically download GEE data for carbon estimation"
    )
    parser.add_argument(
        '--aoi',
        type=str,
        help='Path to AOI raster file'
    )
    parser.add_argument(
        '--bbox',
        nargs=4,
        type=float,
        metavar=('WEST', 'SOUTH', 'EAST', 'NORTH'),
        help='Bounding box coordinates in WGS84'
    )
    parser.add_argument(
        '--start-date',
        type=str,
        default='2023-01-01',
        help='Start date (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--end-date',
        type=str,
        default='2023-12-31',
        help='End date (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='data/raw',
        help='Output directory'
    )
    
    args = parser.parse_args()
    
    # Get bbox
    if args.aoi:
        logger.info(f"Extracting AOI from raster: {args.aoi}")
        bbox = extract_bbox_from_raster(args.aoi)
        logger.info(f"Extracted bbox: {bbox}")
    elif args.bbox:
        bbox = tuple(args.bbox)
    else:
        logger.error("Must provide either --aoi or --bbox")
        sys.exit(1)
    
    # Create downloader and run
    downloader = GEEDataDownloader(
        aoi_bbox=bbox,
        start_date=args.start_date,
        end_date=args.end_date,
        output_dir=Path(args.output)
    )
    
    downloader.download_all()
    
    logger.info("\n✓ Download script completed")


if __name__ == "__main__":
    main()

"""
Convert GEDI CSV export from Google Earth Engine to GeoJSON format

Google Earth Engine exports point coordinates in a special format:
  .geo column: "{lon lat}" (e.g., "{76.8123 9.4567}")

This script:
1. Parses the .geo column to extract lon/lat
2. Creates proper Point geometries
3. Exports as GeoJSON for use in calibration pipeline

Usage:
    python scripts/convert_gedi_csv_to_geojson.py \
      --input data/gedi/gedi_footprints_2019-04-18_2024-12-31.csv \
      --output data/gedi/gedi_points.geojson

Author: Carbon Estimator Team
Date: 2024
"""

import argparse
import sys
from pathlib import Path
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def parse_gee_geometry(geo_string):
    """
    Parse GEE geometry string format: "{lon lat}"
    
    Args:
        geo_string: String in format "{-84.123 10.456}"
        
    Returns:
        tuple: (longitude, latitude)
    """
    try:
        # Remove curly braces and split
        coords = geo_string.strip('{}').split()
        lon = float(coords[0])
        lat = float(coords[1])
        return lon, lat
    except Exception as e:
        logger.error(f"Failed to parse geometry string: {geo_string}")
        raise ValueError(f"Invalid geometry format: {e}")


def convert_gedi_csv_to_geojson(input_csv, output_geojson, height_metric='rh98'):
    """
    Convert GEDI CSV export to GeoJSON
    
    Args:
        input_csv: Path to CSV file from GEE export
        output_geojson: Path for output GeoJSON
        height_metric: Height metric to use as primary 'height' field (default: rh98)
    """
    logger.info(f"Reading CSV: {input_csv}")
    
    # Read CSV
    try:
        df = pd.read_csv(input_csv)
    except Exception as e:
        logger.error(f"Failed to read CSV: {e}")
        sys.exit(1)
    
    logger.info(f"✓ Loaded {len(df)} GEDI footprints")
    
    # Check for required columns
    if '.geo' not in df.columns:
        logger.error("CSV missing '.geo' column - not a valid GEE export")
        logger.info(f"Available columns: {', '.join(df.columns)}")
        sys.exit(1)
    
    if height_metric not in df.columns:
        logger.warning(f"Height metric '{height_metric}' not found. Available metrics:")
        height_cols = [col for col in df.columns if col.startswith('rh')]
        logger.warning(f"  {', '.join(height_cols)}")
        if height_cols:
            height_metric = height_cols[0]
            logger.info(f"Using '{height_metric}' instead")
        else:
            logger.error("No height metrics found in CSV")
            sys.exit(1)
    
    # Parse coordinates
    logger.info("Parsing coordinates from .geo column...")
    try:
        coords = df['.geo'].apply(parse_gee_geometry)
        df['longitude'] = coords.apply(lambda x: x[0])
        df['latitude'] = coords.apply(lambda x: x[1])
    except Exception as e:
        logger.error(f"Failed to parse coordinates: {e}")
        sys.exit(1)
    
    # Create geometries
    logger.info("Creating Point geometries...")
    df['geometry'] = df.apply(
        lambda row: Point(row['longitude'], row['latitude']), 
        axis=1
    )
    
    # Convert to GeoDataFrame
    gdf = gpd.GeoDataFrame(df, geometry='geometry', crs='EPSG:4326')
    
    # Add standardized 'height' column (for ML pipeline)
    gdf['height'] = gdf[height_metric]
    
    # Remove the .geo column (redundant after parsing)
    gdf = gdf.drop(columns=['.geo'])
    
    # Validate heights
    valid_heights = gdf['height'].notna() & (gdf['height'] > 0) & (gdf['height'] < 100)
    n_invalid = (~valid_heights).sum()
    if n_invalid > 0:
        logger.warning(f"Removing {n_invalid} footprints with invalid heights")
        gdf = gdf[valid_heights]
    
    # Statistics
    logger.info("=== GEDI Height Statistics ===")
    logger.info(f"Metric used: {height_metric}")
    logger.info(f"Count: {len(gdf)}")
    logger.info(f"Mean height: {gdf['height'].mean():.2f} m")
    logger.info(f"Std deviation: {gdf['height'].std():.2f} m")
    logger.info(f"Min height: {gdf['height'].min():.2f} m")
    logger.info(f"Max height: {gdf['height'].max():.2f} m")
    logger.info(f"Median: {gdf['height'].median():.2f} m")
    
    # Check spatial extent
    bounds = gdf.total_bounds
    logger.info("=== Spatial Extent ===")
    logger.info(f"Longitude: {bounds[0]:.4f} to {bounds[2]:.4f}")
    logger.info(f"Latitude: {bounds[1]:.4f} to {bounds[3]:.4f}")
    logger.info(f"Width: ~{(bounds[2] - bounds[0]) * 111:.1f} km")
    logger.info(f"Height: ~{(bounds[3] - bounds[1]) * 111:.1f} km")
    
    # Save as GeoJSON
    output_path = Path(output_geojson)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Writing GeoJSON: {output_geojson}")
    try:
        gdf.to_file(output_geojson, driver='GeoJSON')
    except Exception as e:
        logger.error(f"Failed to write GeoJSON: {e}")
        sys.exit(1)
    
    logger.info("✓ Conversion complete!")
    logger.info(f"✓ {len(gdf)} GEDI footprints saved")
    logger.info(f"✓ Ready for calibration pipeline")
    
    return gdf


def main():
    parser = argparse.ArgumentParser(
        description='Convert GEDI CSV from GEE to GeoJSON',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example:
    python scripts/convert_gedi_csv_to_geojson.py \\
      --input data/gedi/gedi_footprints_2019-04-18_2024-12-31.csv \\
      --output data/gedi/gedi_points.geojson

Height Metrics:
    rh98 - 98th percentile (canopy top) - RECOMMENDED
    rh95 - 95th percentile (upper canopy)
    rh75 - 75th percentile (mid-upper canopy)
    rh50 - 50th percentile (mid canopy)
    rh25 - 25th percentile (lower canopy)
        """
    )
    
    parser.add_argument(
        '--input',
        required=True,
        help='Path to input CSV file from GEE export'
    )
    
    parser.add_argument(
        '--output',
        required=True,
        help='Path for output GeoJSON file'
    )
    
    parser.add_argument(
        '--height-metric',
        default='rh98',
        choices=['rh98', 'rh95', 'rh75', 'rh50', 'rh25'],
        help='GEDI height metric to use (default: rh98 = canopy top)'
    )
    
    args = parser.parse_args()
    
    # Validate input exists
    input_path = Path(args.input)
    if not input_path.exists():
        logger.error(f"Input file not found: {args.input}")
        sys.exit(1)
    
    # Convert
    try:
        convert_gedi_csv_to_geojson(
            args.input,
            args.output,
            args.height_metric
        )
    except Exception as e:
        logger.error(f"Conversion failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()

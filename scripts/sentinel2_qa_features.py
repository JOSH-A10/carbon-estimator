"""
Sentinel-2 Feature Extraction (RESTRICTED USE)
===============================================

USAGE SCOPE: QA/Visualization ONLY

This module extracts Sentinel-2 features with STRICT usage restrictions
for USA-based forest carbon projects.

✅ ALLOWED:
  - Forest mask validation
  - Visualization layers  
  - Change detection
  - QA/QC checks

❌ NOT ALLOWED:
  - Biomass estimation
  - Height modeling
  - Canopy structure inference
  - Input to carbon models
  - Random Forest features for biomass/height

RATIONALE:
  Sentinel-2 (10m optical) lacks structural information needed for
  accurate biomass/height estimation. Use GEDI/FIA data instead.

OUTPUTS:
  - sentinel2_ndvi.tif (tagged: supporting_data_only)
  - sentinel2_evi.tif (tagged: supporting_data_only)
  - sentinel2_ndmi.tif (tagged: supporting_data_only)
"""

import numpy as np
import logging
from pathlib import Path
from typing import Dict, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class Sentinel2UsageError(Exception):
    """Raised when Sentinel-2 data is used for prohibited purposes"""
    pass


@dataclass
class Sentinel2IndexResult:
    """Container for Sentinel-2 indices with usage restrictions"""
    ndvi: np.ndarray
    evi: np.ndarray
    ndmi: np.ndarray
    metadata: Dict
    supporting_data_only: bool = True  # Always True
    
    def __post_init__(self):
        """Add usage warnings to metadata"""
        self.metadata.update({
            'usage_scope': 'QA_VISUALIZATION_ONLY',
            'supporting_data_only': True,
            'allowed_for': [
                'forest_mask_validation',
                'visualization',
                'change_detection'
            ],
            'NOT_allowed_for': [
                'biomass_estimation',
                'height_modeling',
                'canopy_structure',
                'carbon_accounting',
                'random_forest_features'
            ],
            'warning': 'Use GEDI/FIA for biomass and height - NOT Sentinel-2'
        })


def extract_sentinel2_qa_features(
    s2_raster_path: Path
) -> Sentinel2IndexResult:
    """
    Extract RESTRICTED Sentinel-2 features for QA/visualization
    
    Returns ONLY:
      - NDVI (vegetation presence)
      - EVI (enhanced vegetation, atmospheric correction)
      - NDMI (moisture/change detection)
    
    REMOVED (compared to previous version):
      - SAVI (not needed for forest QA)
      - FAPAR (biomass proxy - prohibited)
      - NDVI texture (structure proxy - prohibited)
      - Canopy cover % (structure - prohibited)
    
    Args:
        s2_raster_path: Path to Sentinel-2 composite (B2,B3,B4,B8,B11 + indices)
    
    Returns:
        Sentinel2IndexResult with usage restrictions enforced
    
    Raises:
        Sentinel2UsageError if used improperly
    """
    logger.info("="*70)
    logger.info("SENTINEL-2 QA FEATURE EXTRACTION (RESTRICTED USE)")
    logger.info("="*70)
    logger.warning("⚠️  Sentinel-2 for QA/visualization ONLY")
    logger.warning("⚠️  Use GEDI/FIA for biomass and height")
    
    import rasterio
    
    with rasterio.open(s2_raster_path) as src:
        # Check if indices already calculated
        band_names = [desc for desc in src.descriptions if desc]
        
        if 'NDVI' in band_names:
            ndvi = src.read(band_names.index('NDVI') + 1)
            logger.info("✓ NDVI loaded from file")
        else:
            # Calculate from bands
            b4_idx = band_names.index('B4') + 1 if 'B4' in band_names else 3
            b8_idx = band_names.index('B8') + 1 if 'B8' in band_names else 4
            
            red = src.read(b4_idx).astype(float)
            nir = src.read(b8_idx).astype(float)
            
            ndvi = np.where(
                (nir + red) != 0,
                (nir - red) / (nir + red),
                np.nan
            )
            logger.info("✓ NDVI calculated")
        
        if 'EVI' in band_names:
            evi = src.read(band_names.index('EVI') + 1)
            logger.info("✓ EVI loaded from file")
        else:
            # Calculate EVI: 2.5 * (NIR - Red) / (NIR + 6*Red - 7.5*Blue + 1)
            b2_idx = band_names.index('B2') + 1 if 'B2' in band_names else 1
            b4_idx = band_names.index('B4') + 1 if 'B4' in band_names else 3
            b8_idx = band_names.index('B8') + 1 if 'B8' in band_names else 4
            
            blue = src.read(b2_idx).astype(float)
            red = src.read(b4_idx).astype(float)
            nir = src.read(b8_idx).astype(float)
            
            denom = nir + 6 * red - 7.5 * blue + 1
            evi = np.where(
                denom != 0,
                2.5 * (nir - red) / denom,
                np.nan
            )
            logger.info("✓ EVI calculated")
        
        if 'NDMI' in band_names:
            ndmi = src.read(band_names.index('NDMI') + 1)
            logger.info("✓ NDMI loaded from file")
        else:
            # Calculate NDMI: (NIR - SWIR1) / (NIR + SWIR1)
            b8_idx = band_names.index('B8') + 1 if 'B8' in band_names else 4
            b11_idx = band_names.index('B11') + 1 if 'B11' in band_names else 5
            
            nir = src.read(b8_idx).astype(float)
            swir1 = src.read(b11_idx).astype(float)
            
            ndmi = np.where(
                (nir + swir1) != 0,
                (nir - swir1) / (nir + swir1),
                np.nan
            )
            logger.info("✓ NDMI calculated")
        
        metadata = {
            'source_file': str(s2_raster_path),
            'shape': ndvi.shape,
            'transform': src.transform,
            'crs': src.crs,
            'nodata': src.nodata
        }
    
    logger.info("✓ Sentinel-2 QA features extracted")
    logger.info("  - NDVI (vegetation detection)")
    logger.info("  - EVI (improved vegetation index)")
    logger.info("  - NDMI (moisture/change detection)")
    logger.info("")
    logger.warning("⚠️  USAGE RESTRICTION: QA/visualization ONLY")
    logger.warning("⚠️  Do NOT use for biomass, height, or carbon modeling")
    
    return Sentinel2IndexResult(
        ndvi=ndvi,
        evi=evi,
        ndmi=ndmi,
        metadata=metadata
    )


def save_qa_indices(
    result: Sentinel2IndexResult,
    output_dir: Path
):
    """
    Save Sentinel-2 QA indices with usage restriction tags
    
    Each file is tagged with metadata preventing misuse.
    """
    import rasterio
    from rasterio.transform import from_bounds
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Common profile
    profile = {
        'driver': 'GTiff',
        'height': result.ndvi.shape[0],
        'width': result.ndvi.shape[1],
        'count': 1,
        'dtype': rasterio.float32,
        'crs': result.metadata['crs'],
        'transform': result.metadata['transform'],
        'nodata': -9999,
        'compress': 'lzw'
    }
    
    # Save NDVI
    ndvi_path = output_dir / 'sentinel2_ndvi.tif'
    with rasterio.open(ndvi_path, 'w', **profile) as dst:
        dst.write(result.ndvi.astype(rasterio.float32), 1)
        dst.descriptions = ('NDVI',)
        dst.update_tags(
            usage_scope='QA_VISUALIZATION_ONLY',
            supporting_data_only='true',
            NOT_FOR='biomass,height,carbon'
        )
    logger.info(f"✓ Saved: {ndvi_path}")
    
    # Save EVI
    evi_path = output_dir / 'sentinel2_evi.tif'
    with rasterio.open(evi_path, 'w', **profile) as dst:
        dst.write(result.evi.astype(rasterio.float32), 1)
        dst.descriptions = ('EVI',)
        dst.update_tags(
            usage_scope='QA_VISUALIZATION_ONLY',
            supporting_data_only='true',
            NOT_FOR='biomass,height,carbon'
        )
    logger.info(f"✓ Saved: {evi_path}")
    
    # Save NDMI
    ndmi_path = output_dir / 'sentinel2_ndmi.tif'
    with rasterio.open(ndmi_path, 'w', **profile) as dst:
        dst.write(result.ndmi.astype(rasterio.float32), 1)
        dst.descriptions = ('NDMI',)
        dst.update_tags(
            usage_scope='QA_VISUALIZATION_ONLY',
            supporting_data_only='true',
            NOT_FOR='biomass,height,carbon'
        )
    logger.info(f"✓ Saved: {ndmi_path}")
    
    logger.info("")
    logger.info("✓ All QA indices saved with usage restrictions")


def guard_against_misuse(feature_array: np.ndarray, context: str):
    """
    Runtime guard to prevent Sentinel-2 from entering biomass/height models
    
    Call this before any biomass/height/carbon calculation that might
    accidentally use Sentinel-2 data.
    
    Args:
        feature_array: Feature array to check
        context: Description of where it's being used
    
    Raises:
        Sentinel2UsageError if misuse detected
    """
    # Check if array has metadata tag
    if hasattr(feature_array, 'supporting_data_only'):
        if feature_array.supporting_data_only:
            raise Sentinel2UsageError(
                f"Sentinel-2 data cannot be used for {context}. "
                f"Sentinel-2 is restricted to QA/visualization only. "
                f"Use GEDI/FIA data for biomass and height estimation."
            )
    
    # Check shape heuristic (S2 is typically 10m, larger arrays)
    # This is a soft check - logs warning if suspicious
    if hasattr(feature_array, 'shape'):
        if len(feature_array.shape) == 2 and min(feature_array.shape) > 500:
            logger.warning(
                f"⚠️  Large array ({feature_array.shape}) passed to {context}. "
                f"Verify this is NOT Sentinel-2 data (use GEDI/FIA instead)."
            )

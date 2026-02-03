"""
Sentinel-1 Disturbance Detection Module (USA GEDI/FIA Workflows)

USAGE RESTRICTION:
Sentinel-1 SAR backscatter is NOT a reliable estimator of biomass or canopy
height without field calibration (USFS/ESA standards). This module restricts
Sentinel-1 to supporting-only role: disturbance detection and temporal QA.

Rationale:
- SAR backscatter varies with moisture, incidence angle, phenology
- Biomass saturation occurs at ~100 Mg/ha in forests
- Height estimation requires PolInSAR or tomography (not GRD)
- USA standards require GEDI L2A or FIA plots for structural metrics

For structural inference, use:
  • GEDI L2A: Height, fractional cover, canopy structure
  • FIA plots: Ground-truth biomass, DBH, species
  • Sentinel-1: ONLY backscatter change for disturbance detection
"""

import numpy as np
import rasterio
import logging
from pathlib import Path
from typing import Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


class Sentinel1UsageError(Exception):
    """Raised when Sentinel-1 is misused for biomass/height estimation"""
    pass


@dataclass
class Sentinel1BackscatterResult:
    """
    Sentinel-1 backscatter with usage restrictions enforced.
    
    USAGE SCOPE: Disturbance detection and temporal QA only.
    """
    vv_db: np.ndarray
    vh_db: np.ndarray
    metadata: Dict
    supporting_data_only: bool = True  # Enforced
    
    def __post_init__(self):
        """Enforce usage restrictions"""
        if not self.supporting_data_only:
            raise Sentinel1UsageError(
                "Sentinel-1 must be marked as supporting_data_only=True. "
                "SAR backscatter cannot estimate biomass/height without field calibration."
            )
        
        # Add usage tags to metadata
        self.metadata['usage_scope'] = 'SUPPORTING_DATA_ONLY'
        self.metadata['allowed_for'] = [
            'disturbance_detection',
            'temporal_consistency_qa',
            'change_flags'
        ]
        self.metadata['NOT_allowed_for'] = [
            'biomass_estimation',
            'height_estimation',
            'canopy_structure',
            'carbon_accounting',
            'ml_features_for_biomass'
        ]
        self.metadata['rationale'] = (
            'SAR backscatter is not a reliable estimator of biomass or canopy height '
            'without field calibration (USFS/ESA standards)'
        )


def load_sentinel1_backscatter(
    vv_path: Path,
    vh_path: Path
) -> Sentinel1BackscatterResult:
    """
    Load Sentinel-1 VV and VH backscatter (dB) with usage restrictions.
    
    Args:
        vv_path: Path to VV backscatter GeoTIFF
        vh_path: Path to VH backscatter GeoTIFF
    
    Returns:
        Sentinel1BackscatterResult with enforced usage restrictions
    """
    logger.info("Loading Sentinel-1 backscatter (supporting data only)")
    logger.warning("⚠️  Sentinel-1 restricted to disturbance detection - NOT for biomass/height")
    
    with rasterio.open(vv_path) as src:
        vv_db = src.read(1)
        transform = src.transform
        crs = src.crs
    
    with rasterio.open(vh_path) as src:
        vh_db = src.read(1)
    
    metadata = {
        'vv_path': str(vv_path),
        'vh_path': str(vh_path),
        'crs': str(crs),
        'transform': transform,
        'date_loaded': datetime.now().isoformat()
    }
    
    return Sentinel1BackscatterResult(
        vv_db=vv_db,
        vh_db=vh_db,
        metadata=metadata,
        supporting_data_only=True
    )


def detect_disturbance_simple(
    vv_before: np.ndarray,
    vv_after: np.ndarray,
    threshold_db: float = -3.0,
    confidence_level: str = 'medium'
) -> Tuple[np.ndarray, Dict]:
    """
    Simple disturbance detection using VV backscatter change.
    
    USAGE: Binary flag only - does NOT estimate biomass loss.
    
    Args:
        vv_before: VV backscatter (dB) before period
        vv_after: VV backscatter (dB) after period
        threshold_db: Backscatter drop threshold (default -3 dB)
        confidence_level: 'low' or 'medium' (SAR alone = low confidence)
    
    Returns:
        Tuple of (disturbance_flag, metrics)
        - disturbance_flag: Binary (1 = disturbance detected, 0 = no change)
        - metrics: Dict with detection statistics
    """
    logger.info("Running Sentinel-1 disturbance detection (simple threshold method)")
    logger.warning("⚠️  Binary flag only - does NOT estimate biomass loss")
    
    # Calculate backscatter change
    delta_vv = vv_after - vv_before
    
    # Detect sudden drops (deforestation, logging)
    disturbance_flag = (delta_vv < threshold_db).astype(np.uint8)
    
    # Statistics
    total_pixels = disturbance_flag.size
    disturbed_pixels = np.sum(disturbance_flag)
    disturbed_pct = (disturbed_pixels / total_pixels) * 100
    
    metrics = {
        'method': 'simple_backscatter_threshold',
        'threshold_db': threshold_db,
        'confidence': confidence_level,
        'total_pixels': int(total_pixels),
        'disturbed_pixels': int(disturbed_pixels),
        'disturbed_pct': float(disturbed_pct),
        'mean_delta_vv': float(np.mean(delta_vv)),
        'std_delta_vv': float(np.std(delta_vv)),
        'output_type': 'binary_flag_only',
        'limitation': 'Does not quantify biomass loss - use GEDI/FIA for quantitative metrics'
    }
    
    logger.info(f"Disturbance detected in {disturbed_pct:.2f}% of pixels")
    logger.info(f"Confidence level: {confidence_level}")
    logger.info("⚠️  For quantitative biomass loss, compare GEDI L2A or FIA measurements")
    
    return disturbance_flag, metrics


def guard_against_biomass_misuse(data_array: np.ndarray, context: str = ""):
    """
    Runtime guard to prevent Sentinel-1 from entering biomass/height models.
    
    Args:
        data_array: Input array to check
        context: Context string for error message
    
    Raises:
        Sentinel1UsageError if array appears to be SAR data being misused
    """
    # Heuristic: SAR backscatter in dB typically ranges -25 to 0 dB
    if data_array.size == 0:
        return
    
    valid_data = data_array[~np.isnan(data_array)]
    if valid_data.size == 0:
        return
    
    mean_val = np.mean(valid_data)
    
    # Check if data looks like SAR backscatter in dB scale
    if -25 <= mean_val <= 0:
        # Likely SAR data - check if being used inappropriately
        import inspect
        caller_frame = inspect.currentframe().f_back
        caller_function = caller_frame.f_code.co_name
        
        prohibited_contexts = [
            'biomass', 'height', 'carbon', 'agb', 'dbh',
            'canopy_cover', 'structure', 'volume'
        ]
        
        for term in prohibited_contexts:
            if term in caller_function.lower() or term in context.lower():
                raise Sentinel1UsageError(
                    f"Sentinel-1 SAR data detected in prohibited context: '{context}' / '{caller_function}()'. "
                    f"Sentinel-1 backscatter cannot estimate biomass or height without field calibration. "
                    f"Use GEDI L2A or FIA plots for structural metrics. "
                    f"Data range: [{np.min(valid_data):.2f}, {np.max(valid_data):.2f}] dB (typical SAR signature)."
                )


def save_disturbance_flag(
    disturbance_flag: np.ndarray,
    output_path: Path,
    transform,
    crs,
    metadata: Dict
):
    """
    Save disturbance detection flag with metadata tags.
    
    Args:
        disturbance_flag: Binary disturbance flag (0 or 1)
        output_path: Output GeoTIFF path
        transform: Rasterio affine transform
        crs: Coordinate reference system
        metadata: Detection metadata
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Add usage restriction tags
    metadata['supporting_data_only'] = True
    metadata['output_type'] = 'binary_flag'
    metadata['usage_scope'] = 'DISTURBANCE_DETECTION_ONLY'
    metadata['NOT_for'] = 'biomass_loss_quantification'
    
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=disturbance_flag.shape[0],
        width=disturbance_flag.shape[1],
        count=1,
        dtype=rasterio.uint8,
        crs=crs,
        transform=transform,
        nodata=255,
        compress='lzw'
    ) as dst:
        dst.write(disturbance_flag, 1)
        dst.update_tags(**metadata)
    
    logger.info(f"Saved disturbance flag: {output_path}")
    logger.info("⚠️  Binary flag only - does NOT quantify biomass loss")


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == '__main__':
    """
    Example: Sentinel-1 disturbance detection (supporting-only mode)
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Sentinel-1 disturbance detection (supporting data only)'
    )
    parser.add_argument('--vv-before', type=Path, required=True,
                        help='VV backscatter before (dB)')
    parser.add_argument('--vv-after', type=Path, required=True,
                        help='VV backscatter after (dB)')
    parser.add_argument('--output', type=Path, required=True,
                        help='Output disturbance flag path')
    parser.add_argument('--threshold', type=float, default=-3.0,
                        help='Backscatter drop threshold (dB)')
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 80)
    print("SENTINEL-1 DISTURBANCE DETECTION (SUPPORTING DATA ONLY)")
    print("=" * 80)
    print("")
    print("USAGE RESTRICTION:")
    print("  Sentinel-1 SAR cannot estimate biomass loss without field calibration.")
    print("  This tool provides BINARY FLAGS ONLY (disturbance detected: yes/no).")
    print("")
    print("For quantitative biomass loss, use:")
    print("  • GEDI L2A: Compare canopy height before/after")
    print("  • FIA plots: Ground-truth biomass measurements")
    print("=" * 80)
    print("")
    
    # Load before period
    logger.info(f"Loading VV before: {args.vv_before}")
    with rasterio.open(args.vv_before) as src:
        vv_before = src.read(1)
        transform = src.transform
        crs = src.crs
    
    # Load after period
    logger.info(f"Loading VV after: {args.vv_after}")
    with rasterio.open(args.vv_after) as src:
        vv_after = src.read(1)
    
    # Detect disturbance
    disturbance_flag, metrics = detect_disturbance_simple(
        vv_before=vv_before,
        vv_after=vv_after,
        threshold_db=args.threshold,
        confidence_level='medium'
    )
    
    # Save results
    save_disturbance_flag(
        disturbance_flag=disturbance_flag,
        output_path=args.output,
        transform=transform,
        crs=crs,
        metadata=metrics
    )
    
    print("")
    print("=" * 80)
    print("RESULTS:")
    print(f"  Disturbance detected: {metrics['disturbed_pct']:.2f}% of pixels")
    print(f"  Confidence level: {metrics['confidence']}")
    print("")
    print("⚠️  LIMITATION:")
    print("  Binary flag only - does NOT quantify biomass loss.")
    print("  For quantitative metrics, compare GEDI L2A or FIA measurements.")
    print("=" * 80)

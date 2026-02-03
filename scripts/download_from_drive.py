"""
Automatic Google Drive Downloader for GEE Exports

Downloads all files from your Google Drive carbon_estimator folder automatically.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging
import ee
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
import io

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def get_failed_tasks_details():
    """Get detailed information about failed tasks"""
    logger.info("Analyzing failed tasks...")
    
    tasks = ee.data.listOperations()
    failed_tasks = []
    
    for task in tasks:
        metadata = task.get('metadata', {})
        state = metadata.get('state', 'UNKNOWN')
        description = metadata.get('description', 'Unknown')
        
        if state == 'FAILED' and 'sentinel' in description.lower():
            error_message = task.get('error', {}).get('message', 'Unknown error')
            failed_tasks.append({
                'name': description,
                'error': error_message
            })
    
    return failed_tasks


def download_from_google_drive(output_dir: Path):
    """
    Download all files from Google Drive carbon_estimator folder
    
    Args:
        output_dir: Base output directory (data/raw)
    """
    logger.info("\n" + "="*70)
    logger.info("AUTOMATIC GOOGLE DRIVE DOWNLOAD")
    logger.info("="*70)
    
    # Try to use existing Earth Engine credentials
    try:
        # Earth Engine uses the same Google account
        ee.Initialize(project='heroic-bliss-472519-f7')
        logger.info("✓ Using Earth Engine credentials for Drive access")
        
        # Get the credentials from Earth Engine
        credentials = ee.data.get_persistent_credentials()
        
        if credentials is None:
            logger.error("No credentials found. Please authenticate first:")
            logger.error("  earthengine authenticate")
            return
        
        # Build Drive service
        service = build('drive', 'v3', credentials=credentials)
        
        # Search for carbon_estimator folder
        logger.info("\nSearching for 'carbon_estimator' folder in Google Drive...")
        
        folder_query = "name='carbon_estimator' and mimeType='application/vnd.google-apps.folder'"
        folder_results = service.files().list(q=folder_query, fields="files(id, name)").execute()
        folders = folder_results.get('files', [])
        
        if not folders:
            logger.warning("❌ Folder 'carbon_estimator' not found in Google Drive")
            logger.info("\nThis means GEE exports haven't been started yet.")
            logger.info("Go to https://code.earthengine.google.com/tasks and click RUN on tasks")
            return
        
        folder_id = folders[0]['id']
        logger.info(f"✓ Found folder: {folders[0]['name']}")
        
        # List all files in folder
        file_query = f"'{folder_id}' in parents"
        file_results = service.files().list(
            q=file_query,
            fields="files(id, name, size, mimeType)"
        ).execute()
        files = file_results.get('files', [])
        
        if not files:
            logger.warning("❌ No files found in carbon_estimator folder")
            logger.info("\nFiles may still be processing. Check:")
            logger.info("  https://code.earthengine.google.com/tasks")
            return
        
        logger.info(f"✓ Found {len(files)} files to download\n")
        
        # Download each file
        downloaded = 0
        for file in files:
            file_name = file['name']
            file_id = file['id']
            file_size = int(file.get('size', 0))
            
            # Determine output directory
            if 'sentinel2' in file_name.lower():
                dest_dir = output_dir / 'sentinel2'
            elif 'sentinel1' in file_name.lower():
                dest_dir = output_dir / 'sentinel1'
            elif 'gedi' in file_name.lower():
                dest_dir = output_dir / 'gedi'
            else:
                dest_dir = output_dir
            
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_path = dest_dir / file_name
            
            # Skip if already exists
            if dest_path.exists() and dest_path.stat().st_size == file_size:
                logger.info(f"⏭️  Skipping {file_name} (already downloaded)")
                continue
            
            logger.info(f"📥 Downloading {file_name} ({file_size / 1024 / 1024:.2f} MB)...")
            
            try:
                request = service.files().get_media(fileId=file_id)
                fh = io.BytesIO()
                downloader = MediaIoBaseDownload(fh, request)
                
                done = False
                while not done:
                    status, done = downloader.next_chunk()
                    if status:
                        progress = int(status.progress() * 100)
                        logger.info(f"   Progress: {progress}%")
                
                # Write to file
                with open(dest_path, 'wb') as f:
                    f.write(fh.getvalue())
                
                logger.info(f"   ✓ Saved to: {dest_path}")
                downloaded += 1
                
            except Exception as e:
                logger.error(f"   ✗ Failed to download {file_name}: {e}")
        
        logger.info(f"\n{'='*70}")
        logger.info(f"✓ Downloaded {downloaded} files")
        logger.info(f"{'='*70}")
        
    except Exception as e:
        logger.error(f"Drive API error: {e}")
        logger.info("\nAlternative: Manual download from Google Drive")
        logger.info("1. Go to https://drive.google.com/drive/")
        logger.info("2. Find folder 'carbon_estimator'")
        logger.info("3. Select all files → Right-click → Download")
        logger.info("4. Extract and place in data/raw/sentinel2/ and data/raw/sentinel1/")


def main():
    # Initialize EE
    ee.Initialize(project='heroic-bliss-472519-f7')
    
    # Check failed tasks
    logger.info("\n" + "="*70)
    logger.info("CHECKING FAILED TASKS")
    logger.info("="*70)
    
    failed = get_failed_tasks_details()
    
    if failed:
        logger.warning(f"Found {len(failed)} failed tasks:")
        for i, task in enumerate(failed[:10]):
            logger.warning(f"  {i+1}. {task['name']}")
            logger.warning(f"     Error: {task['error'][:100]}")
        
        if len(failed) > 10:
            logger.warning(f"  ... and {len(failed)-10} more")
        
        logger.info("\nCommon reasons for failure:")
        logger.info("  - AOI too small (no pixels after cloud masking)")
        logger.info("  - No data available for date range")
        logger.info("  - Export region outside data coverage")
    else:
        logger.info("✓ No failed tasks found")
    
    # Download from Drive
    output_dir = Path('data/raw')
    download_from_google_drive(output_dir)


if __name__ == "__main__":
    main()

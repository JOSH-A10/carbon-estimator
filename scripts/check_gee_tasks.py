"""Check status of GEE export tasks"""
import ee

ee.Initialize(project='heroic-bliss-472519-f7')

print("Checking your Google Earth Engine export tasks...\n")
print("="*70)

tasks = ee.data.listOperations()

ready = []
running = []
completed = []
failed = []
failed_details = []

for task in tasks:
    metadata = task.get('metadata', {})
    state = metadata.get('state', 'UNKNOWN')
    description = metadata.get('description', 'Unknown')
    
    if 'sentinel' in description.lower() or 'carbon' in description.lower():
        if state == 'READY':
            ready.append(description)
        elif state == 'RUNNING':
            running.append(description)
        elif state == 'SUCCEEDED':
            completed.append(description)
        elif state == 'FAILED':
            error = task.get('error', {}).get('message', 'Unknown error')
            failed.append(description)
            failed_details.append({'task': description, 'error': error})

print(f"📋 READY (waiting for you to click RUN): {len(ready)}")
for desc in ready[:5]:
    print(f"   - {desc}")
if len(ready) > 5:
    print(f"   ... and {len(ready)-5} more")

print(f"\n⏳ RUNNING (currently processing): {len(running)}")
for desc in running[:5]:
    print(f"   - {desc}")

print(f"\n✅ COMPLETED: {len(completed)}")
print(f"❌ FAILED: {len(failed)}")

# Show failed task errors
if failed_details:
    print(f"\n❌ FAILED TASK ERRORS (showing first 10):")
    error_groups = {}
    for detail in failed_details:
        error_msg = detail['error']
        if error_msg not in error_groups:
            error_groups[error_msg] = []
        error_groups[error_msg].append(detail['task'])
    
    for i, (error, tasks) in enumerate(error_groups.items()):
        if i >= 5:  # Show only 5 unique errors
            break
        print(f"\n  Error: {error}")
        print(f"  Affected tasks ({len(tasks)}):")
        for task in tasks[:3]:
            print(f"    - {task}")
        if len(tasks) > 3:
            print(f"    ... and {len(tasks)-3} more")

print("\n" + "="*70)

if ready:
    print("\n⚠️  YOU NEED TO START THESE TASKS!")
    print("   Go to: https://code.earthengine.google.com/tasks")
    print("   Click RUN on each task (or select all and bulk run)")
elif running:
    print("\n⏳ Tasks are processing... Check back in 10-30 minutes")
elif completed:
    print("\n✅ Tasks complete! Download from Google Drive:")
    print("   https://drive.google.com/drive/folders/")
    print("   Look for folder: carbon_estimator")
else:
    print("\n❓ No tasks found. You may need to run download script again:")
    print("   python scripts/download_gee_data.py --aoi data/raw/FUSED_AOI_2023_2024.tif")

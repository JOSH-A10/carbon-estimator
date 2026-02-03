"""Auto-start GEE export tasks"""
import ee
from dotenv import load_dotenv
import os
import time

load_dotenv()
ee.Initialize(project=os.getenv('GEE_PROJECT'))

print("Checking GEE tasks...")
tasks = ee.data.getTaskList()

ready_tasks = [t for t in tasks if t['state'] == 'READY']

if ready_tasks:
    print(f"\nFound {len(ready_tasks)} READY tasks:")
    for task in ready_tasks:
        print(f"  - {task['description']}: {task['state']}")
        print(f"    Starting task {task['id']}...")
        ee.data.startProcessing(task['id'], {})
        print(f"    ✓ Started!")
    
    print(f"\n✓ All tasks started. Monitoring progress...")
    print("This will take 5-15 minutes. Press Ctrl+C to stop monitoring.\n")
    
    try:
        while True:
            time.sleep(30)
            tasks = ee.data.getTaskList()
            active = [t for t in tasks if t['id'] in [rt['id'] for rt in ready_tasks]]
            
            for task in active:
                state = task['state']
                if state == 'COMPLETED':
                    print(f"✓ {task['description']}: COMPLETED")
                elif state == 'RUNNING':
                    print(f"⏳ {task['description']}: RUNNING...")
                elif state == 'FAILED':
                    print(f"❌ {task['description']}: FAILED")
                    print(f"   Error: {task.get('error_message', 'Unknown')}")
            
            if all(t['state'] in ['COMPLETED', 'FAILED', 'CANCELLED'] for t in active):
                print("\n✓ All tasks finished!")
                completed = [t for t in active if t['state'] == 'COMPLETED']
                print(f"\nCompleted: {len(completed)}/{len(active)}")
                print("\nNext: Download from Google Drive folder 'carbon_estimator_gedi'")
                break
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped. Tasks continue running in background.")
        print("Check status at: https://code.earthengine.google.com/tasks")
else:
    print("\nNo READY tasks found.")
    running = [t for t in tasks if t['state'] == 'RUNNING']
    if running:
        print(f"Found {len(running)} RUNNING tasks:")
        for task in running:
            print(f"  - {task['description']}")

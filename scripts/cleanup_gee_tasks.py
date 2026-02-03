"""
Cancel all failed GEE tasks to clean up the task list

This will cancel all FAILED tasks to make room for new ones.
"""

import ee

ee.Initialize(project='heroic-bliss-472519-f7')

print("Canceling failed GEE tasks...\n")
print("="*70)

tasks = ee.data.listOperations()

failed_tasks = []

for task in tasks:
    metadata = task.get('metadata', {})
    state = metadata.get('state', 'UNKNOWN')
    description = metadata.get('description', 'Unknown')
    task_name = task.get('name', '')
    
    if state == 'FAILED' and ('sentinel' in description.lower() or 'carbon' in description.lower()):
        failed_tasks.append({'name': task_name, 'description': description})

print(f"Found {len(failed_tasks)} failed tasks to cancel")

if failed_tasks:
    confirm = input(f"\nCancel all {len(failed_tasks)} failed tasks? (yes/no): ")
    if confirm.lower() == 'yes':
        for task in failed_tasks:
            try:
                ee.data.cancelOperation(task['name'])
                print(f"  ✓ Canceled: {task['description']}")
            except Exception as e:
                print(f"  ✗ Failed to cancel {task['description']}: {e}")
        print(f"\n✓ Canceled {len(failed_tasks)} tasks")
    else:
        print("Canceled operation.")
else:
    print("No failed tasks found.")

print("="*70)

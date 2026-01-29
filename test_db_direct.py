import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from database import save_test_result, get_all_history, init_db

print("Initializing DB...")
init_db()

print("Saving test result...")
try:
    new_id = save_test_result(
        endpoint="http://test.com",
        method="GET",
        testing_level="Basic",
        summary={"total": 1, "passed": 1},
        test_cases=[{"name": "test1", "status": "pass"}]
    )
    print(f"Saved with ID: {new_id}")
except Exception as e:
    print(f"Error saving: {e}")

print("Fetching history...")
history = get_all_history()
print(f"History count: {len(history)}")
print(history)

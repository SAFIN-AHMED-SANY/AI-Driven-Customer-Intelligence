"""Send all scheduled reports that are due.
Run it every hour:
  Windows Task Scheduler:  python C:\\path\\to\\project\\send_scheduled_reports.py   (start in the project folder)
  Linux / cron:            0 * * * *  cd /path/to/project && python send_scheduled_reports.py
"""
import os
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())

import accounts  # noqa: E402
import scheduling  # noqa: E402

accounts.init_db()
results = scheduling.run_due()
for sid, ok, err in results:
    print(f"schedule {sid}: {'sent' if ok else 'FAILED - ' + err}")
print(f"{len(results)} report(s) processed.")

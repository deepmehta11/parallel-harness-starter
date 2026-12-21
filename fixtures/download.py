"""The export button's download handler. Read a JSON body and write a CSV."""

import csv
import json
import sys

payload = json.load(sys.stdin)
writer = csv.DictWriter(sys.stdout, fieldnames=["id", "item"])
writer.writeheader()
writer.writerows(payload.get("orders", []))

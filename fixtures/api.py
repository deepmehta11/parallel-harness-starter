"""Example order API. Write the JSON response body to stdout."""

import json

print(json.dumps({"orders": [{"id": "A17", "item": "Tea, green"}]}))

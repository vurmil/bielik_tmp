#!/bin/sh
# Zapisuje kontrakt API dla pozostałych zespołów.
cd "$(dirname "$0")" && .venv/bin/python -c '
import json
from app.main import app
print(json.dumps(app.openapi(), ensure_ascii=False, indent=2))' > ../specs/openapi.json

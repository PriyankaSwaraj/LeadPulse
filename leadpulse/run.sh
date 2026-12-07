#!/bin/sh
cd "$(dirname "$0")"
python3 -m pip install -q -r requirements.txt
(sleep 3; (xdg-open http://127.0.0.1:8000 || open http://127.0.0.1:8000) >/dev/null 2>&1) &
python3 -m uvicorn api.app:app --port 8000

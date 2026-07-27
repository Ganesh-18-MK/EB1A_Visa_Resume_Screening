#!/usr/bin/env bash
# Starts the static frontend alone (port 5501, matches backend CORS whitelist).
set -e
cd "$(dirname "$0")/../frontend"
python3 -m http.server 5501

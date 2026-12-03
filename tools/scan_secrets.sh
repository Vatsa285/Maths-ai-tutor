#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python tools/scan_secrets.py
if command -v gitleaks >/dev/null 2>&1; then gitleaks git --redact; fi

#!/bin/sh
# Linux/macOS: generate the synthetic data set and check it against data/MANIFEST.csv.
# Creates a virtual environment (.venv), installs the pinned versions and runs generate_data.py.
# Takes about 1-2 minutes on four cores.
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python generate_data.py --workers 4

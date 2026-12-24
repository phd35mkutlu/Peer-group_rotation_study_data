@echo off
REM Windows: generate the synthetic data set and check it against data\MANIFEST.csv.
REM Creates a virtual environment (.venv), installs the pinned versions and runs generate_data.py.
REM Takes about 1-2 minutes on four cores.
cd /d "%~dp0"
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
python generate_data.py --workers 4
pause

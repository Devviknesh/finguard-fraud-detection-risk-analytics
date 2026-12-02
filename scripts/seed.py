import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED_SCRIPT = ROOT / "backend" / "scripts" / "seed_db.py"
VENV_PYTHON = ROOT / "backend" / ".venv" / "Scripts" / "python.exe"

python_exe = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable
sys.exit(subprocess.call([python_exe, str(SEED_SCRIPT), *sys.argv[1:]]))

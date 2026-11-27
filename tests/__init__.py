import sys
from pathlib import Path

# Make `labor_platform` importable without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

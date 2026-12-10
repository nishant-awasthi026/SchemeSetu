"""Makes the Backend folder importable when running `pytest` from here."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

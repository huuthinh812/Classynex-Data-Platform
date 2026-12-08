import sys
from pathlib import Path

# Make `import ask` work when pytest runs from the repo root or from dashboard/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

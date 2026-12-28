import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "radar"), str(RAIZ / "inbox"), str(RAIZ / "agente")]

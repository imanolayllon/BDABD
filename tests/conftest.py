"""Las pruebas importan los módulos del ETL como lo hace run_etl.py (desde la carpeta 04_ETL)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "04_ETL"))

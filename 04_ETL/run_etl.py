"""
Ejecuta todo el ETL en orden (e03 a e06) y guarda la salida en 07_Evidencias/etl_log.txt
Uso: python run_etl.py   (Anaconda Prompt, entorno etl_bi, dentro de 04_ETL)
"""
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
PASOS = ["e03_transformar_precios.py", "e04_transformar_registro.py", "e05_cargar_dw.py", "e06_validar_carga.py"]
LOG = CARPETA.parent / "07_Evidencias" / "etl_log.txt"

with open(LOG, "w", encoding="utf-8") as log:
    for paso in PASOS:
        cabecera = f"\n{'=' * 70}\n{datetime.now():%Y-%m-%d %H:%M:%S}  {paso}\n{'=' * 70}"
        print(cabecera, flush=True)
        log.write(cabecera + "\n")
        # La salida de cada paso se muestra en vivo y se copia al log
        r = subprocess.Popen([sys.executable, str(CARPETA / paso)], cwd=CARPETA, text=True, encoding="utf-8",
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, errors="replace",
                             env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"})
        for linea in r.stdout:
            print(linea, end="", flush=True)
            log.write(linea)
        r.wait()
        if r.returncode != 0:                       # se detiene en el primer paso que falle
            print(f"\nEl paso {paso} falló. Revisa el error de arriba.")
            sys.exit(1)

print(f"\nETL completo. Log guardado en {LOG}")

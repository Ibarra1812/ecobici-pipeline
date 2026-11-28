"""Pipeline Ecobici completo: raw → bronze → silver → gold → reportes.

Uso: python main.py
"""

import logging
import time

from src import bronze, gold, reportes, silver

PASOS = [("bronze", bronze.ejecutar), ("silver", silver.ejecutar), ("gold", gold.ejecutar),
         ("reportes", reportes.ejecutar)]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    log = logging.getLogger("pipeline")
    inicio = time.perf_counter()
    for nombre, paso in PASOS:
        t = time.perf_counter()
        log.info("===== %s =====", nombre.upper())
        paso()
        log.info("===== %s terminado en %.0f s =====", nombre, time.perf_counter() - t)
    log.info("Pipeline completo en %.0f s", time.perf_counter() - inicio)


if __name__ == "__main__":
    main()

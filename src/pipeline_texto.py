# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Comparo texto crudo y procesado en las respuestas de mi detector de duplicidad en cuentas medicas.
import json
from pathlib import Path

from .pipeline_limpieza import procesar_texto

# Comparo la coincidencia de palabras sobre texto crudo y sobre texto procesado.
# Uso las respuestas reales que precision.py ya genero con consultar_modelo
# y guardo en resultados/resultados_metricas.json (asi no gasto cuota otra vez).


def coincidencia(tokens_referencia, tokens_respuesta):
    if not tokens_referencia:
        return 0.0
    comunes = set(tokens_referencia) & set(tokens_respuesta)
    return len(comunes) / len(set(tokens_referencia))


def main():
    raiz = Path(__file__).resolve().parents[1]
    ruta_resultados = raiz / "resultados/resultados_metricas.json"

    if not ruta_resultados.exists():
        print("Todavía no existe resultados/resultados_metricas.json.")
        print("Ejecuta primero: python -m src.precision")
        return

    with ruta_resultados.open("r", encoding="utf-8") as archivo:
        resultados = json.load(archivo)

    for caso in resultados:
        referencia = caso["referencia"]
        respuesta = caso["respuesta"]

        pct_crudo = coincidencia(referencia.split(), respuesta.split())
        pct_proc = coincidencia(
            procesar_texto(referencia),
            procesar_texto(respuesta)
        )

        print(f"[Caso {caso['id']}] Coincidencia texto crudo: {pct_crudo:.1%}")
        print(f"[Caso {caso['id']}] Coincidencia texto procesado: {pct_proc:.1%}")


if __name__ == "__main__":
    main()

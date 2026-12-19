# Proyecto: detector de duplicidad de prestaciones en cuentas medicas. Servicio integrado: indice persistido, consulta con citas, logs sin texto crudo y supervision humana.
import json
import sys
import time

from dotenv import load_dotenv

from .grafo_supervision import construir_grafo, resolver, solicitar_despliegue
from .logging_rag import RUTA_LOGS, configurar_logging, evento, procesar_consulta
from .rag_indexer import CARPETA_CORPUS, CARPETA_DB, cargar_corpus, crear_chunks, indexar_corpus
from .registro_prompts import construir_registro
from .registro_rag import MODELO, calcular_costo

# Este es mi servicio final del Gate 2. Junto lo que construi por separado:
#   1) indice persistido e incremental (rag_indexer)
#   2) recuperacion, filtro de inyeccion, citas y logs con trace_id (logging_rag)
#   3) punto de supervision humana sobre la version del prompt (grafo_supervision)
#
# Uso (desde la raiz):
#   python -m src.servicio_rag                 -> indexa, hace 1 consulta real y prueba la supervision (aprobar y rechazar)
#   python -m src.servicio_rag interactivo     -> igual, pero la decision la escribo yo (s o n)
#   python -m src.servicio_rag demo <modelo>   -> segundo argumento opcional: otro modelo de Gemini

PREGUNTA_EJEMPLO = "¿Dar paracetamol dos veces en el día es un cobro duplicado?"


def asegurar_indice(persist_directory=CARPETA_DB, embeddings=None, carpeta_corpus=CARPETA_CORPUS):
    """Abro el indice persistido y lo dejo al dia. Si ya estaba completo no calculo ningun embedding;
    si no existia, lo construyo. Devuelvo el estado para dejarlo registrado."""
    chunks = crear_chunks(cargar_corpus(carpeta_corpus))
    vectorstore, resumen = indexar_corpus(chunks, persist_directory, embeddings)
    if resumen["nuevos_o_modificados"] == resumen["total_en_indice"]:
        estado = "indice_creado"
    elif resumen["nuevos_o_modificados"] or resumen["borrados"]:
        estado = "indice_actualizado"
    else:
        estado = "indice_reutilizado"
    return vectorstore, estado, resumen


def consultar(pregunta, vectorstore, modelo, k=3, nombre_modelo=MODELO):
    """Una consulta completa. Devuelvo la respuesta con sus fuentes escritas al final,
    el trace_id, la latencia y el costo estimado de la generacion."""
    inicio = time.perf_counter()
    resultado = procesar_consulta(pregunta, vectorstore, modelo, k=k)
    resultado["latencia_ms"] = round((time.perf_counter() - inicio) * 1000, 1)
    resultado["costo_usd_generacion"] = calcular_costo(resultado.get("tokens"), nombre_modelo)
    if resultado["fuentes"]:
        resultado["respuesta"] = resultado["respuesta"].strip() + "\n\nFuentes: " + ", ".join(resultado["fuentes"])
    return resultado


def ejecutar_servicio(pregunta, vectorstore, modelo, k=3):
    """Forma corta que usa verificacion/test_gate2.py: devuelvo (respuesta, fuentes)."""
    resultado = consultar(pregunta, vectorstore, modelo, k=k)
    return resultado["respuesta"], resultado["fuentes"]


def crear_supervision():
    """Devuelvo (app, entrada): mi grafo de supervision compilado con checkpointer y el estado inicial."""
    registro = construir_registro()
    actual, nueva = registro.versiones[0], registro.versiones[-1]
    entrada = {
        "huella_nueva": nueva["huella"], "huella_actual": actual["huella"],
        "nota": nueva["nota"], "aprobado": False, "activa": actual["huella"],
    }
    return construir_grafo(), entrada


def probar_supervision(interactivo=False):
    """Pauso de verdad el despliegue de una version nueva del prompt y lo retomo con una decision."""
    app = construir_grafo()
    registro = construir_registro()
    actual, nueva = registro.versiones[0], registro.versiones[-1]
    decisiones = [None] if interactivo else [True, False]
    for decision in decisiones:
        config, resultado = solicitar_despliegue(app, actual, nueva)
        assert "__interrupt__" in resultado, "el grafo debia pausarse en el punto de supervision"
        print("pausado, pendiente:", app.get_state(config).interrupts[0].value)
        if interactivo:
            decision = input("¿Aprobar la nueva versión del prompt? (s/n): ").strip().lower() in ("s", "si", "sí")
        else:
            print("decision simulada para la demostracion:", "aprobar" if decision else "rechazar")
        final = resolver(app, config, decision)
        print("estado final:", {k: final[k] for k in ("aprobado", "activa")})


def main():
    argumentos = sys.argv[1:]
    interactivo = bool(argumentos) and argumentos[0] == "interactivo"
    nombre_modelo = argumentos[1] if len(argumentos) > 1 else MODELO
    load_dotenv()
    configurar_logging(RUTA_LOGS)

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        from .rag_indexer import crear_embeddings
        embeddings = crear_embeddings()
        vectorstore, estado, resumen = asegurar_indice(embeddings=embeddings)
        evento(estado, **resumen)

        modelo = ChatGoogleGenerativeAI(model=nombre_modelo)
        resultado = consultar(PREGUNTA_EJEMPLO, vectorstore, modelo, nombre_modelo=nombre_modelo)
    except Exception as error:
        # Un fallo externo (cuota, red, clave) termina con un mensaje corto, sin traceback.
        primera_linea = str(error).splitlines()[0][:200] if str(error) else type(error).__name__
        raise SystemExit(f"No se pudo completar la consulta ({type(error).__name__}): {primera_linea}")

    print("\n--- respuesta del servicio ---")
    print(json.dumps({k: v for k, v in resultado.items() if k != "descartados"}, ensure_ascii=False, indent=2))
    if not resultado["fuentes"]:
        raise SystemExit("La respuesta no trajo ninguna fuente: no la acepto como valida.")

    print("\n--- punto de supervision humana ---")
    probar_supervision(interactivo)
    print("\nProceso terminado sin errores.")


if __name__ == "__main__":
    main()

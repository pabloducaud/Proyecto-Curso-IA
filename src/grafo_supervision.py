import sys
import uuid
from datetime import datetime
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver #Punto de guardado del estado pausado
from langgraph.graph import END, START, StateGraph #Grafo: nodos y conexiones
from langgraph.types import Command, interrupt #Pausar y retomar un paso

from .registro_prompts import construir_registro

# Punto de supervision humana de mi detector de duplicidad: ninguna version nueva del prompt se activa
# en produccion sin que una persona la apruebe. Uso (desde la raiz):
#   python -m src.grafo_supervision              -> prueba los dos caminos (aprobar y rechazar)
#   python -m src.grafo_supervision interactivo  -> una persona decide escribiendo s o n


class EstadoDespliegue(TypedDict):
    huella_nueva: str
    huella_actual: str
    nota: str
    aprobado: bool
    activa: str


registro_decisiones = []


def proponer(estado: EstadoDespliegue):
    print(f"nodo proponer: version {estado['huella_nueva']} reemplazaria a {estado['huella_actual']}")
    return {}


def supervisar(estado: EstadoDespliegue):
    # Aqui el grafo se detiene de verdad: "aplicar" no corre hasta recibir Command(resume=...).
    decision = interrupt({
        "motivo": "aprobar nueva version del prompt de auditoria en produccion",
        "huella_propuesta": estado["huella_nueva"],
        "huella_actual": estado["huella_actual"],
        "cambio": estado["nota"],
    })
    if not isinstance(decision, bool):
        # Un texto como "no" seria verdadero en Python: solo acepto True o False.
        raise ValueError("La decision debe ser True o False")
    return {"aprobado": decision}


def aplicar(estado: EstadoDespliegue):
    registro_decisiones.append({
        "huella": estado["huella_nueva"], "aprobado": estado["aprobado"],
        "fecha_hora": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
    })
    if estado["aprobado"]:
        print("nodo aplicar: version", estado["huella_nueva"], "ACTIVADA")
        return {"activa": estado["huella_nueva"]}
    print("nodo aplicar: version", estado["huella_nueva"], "RECHAZADA, se mantiene", estado["huella_actual"])
    return {"activa": estado["huella_actual"]}


def construir_grafo(checkpointer=None):
    grafo = StateGraph(EstadoDespliegue)
    grafo.add_node("proponer", proponer)
    grafo.add_node("supervisar", supervisar)
    grafo.add_node("aplicar", aplicar)
    grafo.add_edge(START, "proponer")
    grafo.add_edge("proponer", "supervisar")
    grafo.add_edge("supervisar", "aplicar")
    grafo.add_edge("aplicar", END)
    #Sin checkpointer no hay donde guardar el estado pausado
    return grafo.compile(checkpointer=checkpointer or InMemorySaver())


def nuevo_thread_id(prefijo="despliegue-prompt"):
    # Un thread_id por solicitud: reutilizarlo pisaria una aprobacion pendiente sin avisar.
    return f"{prefijo}-{uuid.uuid4().hex[:8]}"


def solicitar_despliegue(app, version_actual, version_nueva):
    config = {"configurable": {"thread_id": nuevo_thread_id()}}
    resultado = app.invoke({
        "huella_nueva": version_nueva["huella"], "huella_actual": version_actual["huella"],
        "nota": version_nueva["nota"], "aprobado": False, "activa": version_actual["huella"],
    }, config=config)
    return config, resultado


def resolver(app, config, aprobar):
    """Retoma solo si hay una aprobacion pendiente; evita aprobar dos veces o algo que nadie reviso."""
    snapshot = app.get_state(config)
    if not snapshot.next:
        raise ValueError("este thread_id no tiene ninguna aprobacion pendiente")
    return app.invoke(Command(resume=aprobar), config=config)


if __name__ == "__main__":
    registro = construir_registro()
    v1, v2 = registro.versiones
    app = construir_grafo()
    interactivo = len(sys.argv) > 1 and sys.argv[1] == "interactivo"

    caminos = [None] if interactivo else [True, False]
    for decision in caminos:
        print("\n" + "=" * 60)
        config, resultado = solicitar_despliegue(app, v1, v2)
        print("1) tras invocar, ¿quedó pausado?", "__interrupt__" in resultado)
        pendiente = app.get_state(config)
        print("2) siguiente nodo:", pendiente.next, "| pendiente:", pendiente.interrupts[0].value)

        if interactivo:
            texto = input("¿Aprobar la nueva versión del prompt? (s/n): ").strip().lower()
            decision = texto in ("s", "si", "sí")

        final = resolver(app, config, decision)
        print("3) estado final:", {k: final[k] for k in ("aprobado", "activa")})

        try:
            resolver(app, config, True)
        except ValueError as error:
            print("4) segundo intento de aprobar la misma solicitud:", error)

    print("\nDecisiones registradas:", registro_decisiones)

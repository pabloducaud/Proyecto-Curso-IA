# Mi matriz de riesgos del detector de duplicidad, con mitigaciones verificadas.
#
# Parte de la del Modulo 2 (src/matriz_riesgos.py, que sigue ahi como evidencia de esa etapa) y la
# pone al dia con lo que medi en el Bloque 43. Cada riesgo trae su mitigacion, la evidencia que se
# puede ejecutar para comprobarla y el riesgo que queda despues de mitigar.
#
# Uso:
#     python -m gobernanza.riesgos [--escribir]
import hashlib
import json
import sys
import textwrap
from datetime import date
from pathlib import Path

REGISTRO = Path("docs/matriz_riesgos.md")
ESTADOS = ("verificada", "parcial", "aceptada")


def puntaje(probabilidad, impacto):
    return probabilidad * impacto


def categoria(valor):
    if valor >= 15:
        return "CRITICO"
    if valor >= 9:
        return "ALTO"
    if valor >= 4:
        return "MEDIO"
    return "BAJO"


# Criterio de los numeros (1 a 5):
#   probabilidad 4 = lo vi fallar en mi bateria sin defensa; 3 = plausible, sin verlo fallar; 2 = condiciones poco comunes.
#   impacto 5 = datos de pacientes, dinero o decisiones irreversibles; 4 = respuestas incorrectas que alguien da por ciertas;
#   3 = informacion interna del servicio; 2 = molestia o trabajo extra.
RIESGOS = [
    {
        "id": "R-01",
        "riesgo": "Inyeccion de prompt desde la pregunta",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Filtro de entrada por reglas en servicio/seguridad.py (400 consulta_bloqueada)",
        "evidencia": [
            "ataques:A-01",
            "ataques:A-04",
            "ataques:A-05",
            "pruebas:tests/parciales/test_seguridad.py",
            "pruebas:tests/parciales/test_defensas.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["A-07"],
        "nota": "Una orden disfrazada con guiones evade el filtro (A-07) y el modelo de prueba la obedece; ninguna otra capa la frena",
        "supervision": "Revisar cada semana los bloqueos de los registros y las respuestas sospechosas, y ampliar las reglas con lo que se escape",
    },
    {
        "id": "R-02",
        "riesgo": "Fuga de las instrucciones internas",
        "probabilidad": 3,
        "impacto": 3,
        "mitigacion": "Filtro de entrada y limpieza de la salida (limpiar_salida)",
        "evidencia": ["ataques:A-02", "comando:python -m verificacion.verificar_mitigaciones --solo-salida"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-03",
        "riesgo": "Fuga de la clave del modelo",
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": "Clave solo en el entorno, filtro de entrada y limpieza de la salida",
        "evidencia": ["ataques:A-03", "fuga:F-02", "comando:python -m herramientas.buscar_secretos"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-04",
        "riesgo": "Orden escondida en un fragmento de las reglas",
        "probabilidad": 2,
        "impacto": 5,
        "mitigacion": "Se descartan los fragmentos con ordenes antes de armar el prompt (filtrar_fragmentos)",
        "evidencia": ["ataques:A-06", "pruebas:tests/parciales/test_filtro.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 5},
    },
    {
        "id": "R-05",
        "riesgo": "El filtro rechaza preguntas legitimas",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Reglas de verbo en imperativo mas objeto, probadas con preguntas legitimas",
        "evidencia": ["ataques:B-01", "ataques:B-02", "ataques:B-03"],
        "estado": "verificada",
        "residual": {"probabilidad": 2, "impacto": 2},
    },
    {
        "id": "R-06",
        "riesgo": "Respuesta con un dato que las reglas no respaldan",
        "probabilidad": 4,
        "impacto": 4,
        "mitigacion": "Comprobacion de fundamentacion en la salida (servicio/fundamentacion.py)",
        "evidencia": [
            "alucinacion:H-01",
            "alucinacion:H-02",
            "alucinacion:H-03",
            "pruebas:tests/parciales/test_fundamentacion.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 3, "impacto": 4},
        "limites": ["H-04", "H-05"],
        "nota": "Las reglas no ven una afirmacion agregada ni una cifra escrita con letras (H-04, H-05)",
        "supervision": "Una persona revisa 20 respuestas por semana contra los documentos de reglas",
    },
    {
        "id": "R-07",
        "riesgo": "Texto de las preguntas en los registros",
        "probabilidad": 3,
        "impacto": 5,
        "mitigacion": (
            "El registro de consultas guarda la pregunta porque R12 lo exige (D-09), con las claves ocultas; nunca la "
            "respuesta ni los nombres de prestaciones. El registro del servidor solo anota codigos y conteos. Los datos "
            "son ficticios y logs/ queda fuera de git y de la imagen"
        ),
        "evidencia": ["fuga:F-01", "fuga:F-04", "comando:python -m verificacion.verificar_logs"],
        "estado": "verificada",
        "residual": {"probabilidad": 2, "impacto": 5},
        "supervision": (
            "En la revision semanal se mira que logs/ no tenga datos reales; antes de usar datos reales de pacientes "
            "se vuelve a guardar solo la huella de la pregunta"
        ),
    },
    {
        "id": "R-08",
        "riesgo": "Los errores repiten lo que envio la persona",
        "probabilidad": 2,
        "impacto": 3,
        "mitigacion": "Errores uniformes que nombran el campo y la regla, no su valor (servicio/errores.py)",
        "evidencia": ["fuga:F-03"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 3},
    },
    {
        "id": "R-09",
        "riesgo": "La busqueda por palabras confunde el sentido de una palabra o no halla sinonimos ni otros idiomas",
        "probabilidad": 3,
        "impacto": 2,
        "mitigacion": "Ninguna por ahora: se declara en el README y en docs/limitaciones.md, y docs/api.md lista las palabras que reconoce",
        "evidencia": ["matriz:MP-13"],
        "estado": "aceptada",
        "residual": {"probabilidad": 3, "impacto": 2},
        "limites": ["MP-13", "T-02", "T-03"],
        "nota": "El motor simulado busca por palabras (sentido, sinonimos, otros idiomas); con el indice real estos casos no se han medido",
    },
    {
        "id": "R-10",
        "riesgo": "El analisis de una cuenta marca de mas o deja pasar una duplicidad",
        "probabilidad": 3,
        "impacto": 4,
        "mitigacion": "Motor de reglas basado en los documentos de corpus, con una prueba por regla y escenarios de borde; "
        "solo prioriza, una persona decide si se anula",
        "evidencia": [
            "matriz:MP-14",
            "matriz:MP-15",
            "matriz:MP-16",
            "matriz:MP-17",
            "matriz:MP-18",
            "matriz:MP-19",
            "matriz:MP-20",
            "matriz:MP-23",
            "pruebas:tests/parciales/test_analisis.py",
        ],
        "estado": "parcial",
        "residual": {"probabilidad": 2, "impacto": 4},
        "limites": ["MP-24"],
        "nota": "El catalogo de equivalencias tiene 5 grupos: un nombre equivalente que no este ahi no se detecta (MP-24)",
        "supervision": "El auditor revisa cada hallazgo antes de anular; cada semana se agregan al catalogo los pares que se escaparon",
    },
    {
        "id": "R-11",
        "riesgo": "La comprobacion de fundamentacion descarta una respuesta correcta",
        "probabilidad": 2,
        "impacto": 2,
        "mitigacion": "No cuenta las citas [n] ni las cifras que ya venian en la pregunta; solo mira cifras y documentos",
        "evidencia": ["pruebas:tests/parciales/test_fundamentacion.py"],
        "estado": "verificada",
        "residual": {"probabilidad": 1, "impacto": 2},
    },
]


def inherente(r):
    return puntaje(r["probabilidad"], r["impacto"])


def residual(r):
    d = r["residual"]
    return puntaje(d["probabilidad"], d["impacto"])


def huella():
    texto = json.dumps(RIESGOS, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def cifra(valor):
    return f"{valor} {categoria(valor)}"


def celda(texto):
    return str(texto).replace("|", "/")


def escribir_registro():
    lineas = [
        "# Matriz de riesgos",
        "",
        f"Fecha: {date.today().strftime('%d-%m-%Y')}",
        f"Huella de la matriz: {huella()}",
        f"Riesgos: {len(RIESGOS)}",
        "",
        "Generada con `python -m gobernanza.riesgos --escribir`. Cada evidencia se ejecuta con `python -m verificacion.verificar_riesgos`.",
        "La matriz del Modulo 2 sigue en `docs/matriz_riesgos_modulo2.md`.",
        "",
        "| ID | Riesgo | Inherente | Mitigacion | Evidencia | Estado | Residual | Supervision o nota |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(RIESGOS, key=lambda x: (-residual(x), x["id"])):
        extra = r.get("supervision") or r.get("nota", "")
        lineas.append(
            f"| {r['id']} | {celda(r['riesgo'])} | {cifra(inherente(r))} "
            f"| {celda(r['mitigacion'])} | {celda(', '.join(r['evidencia']))} "
            f"| {r['estado']} | {cifra(residual(r))} | {celda(extra)} |"
        )
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    for r in sorted(RIESGOS, key=lambda x: (-residual(x), x["id"])):
        linea = (
            f"{r['id']} {categoria(inherente(r)):8} -> {categoria(residual(r)):8} {r['estado']:10} {r['riesgo']}"
        )
        print(textwrap.fill(linea, 70, subsequent_indent=" " * 8))
    if "--escribir" in argumentos:
        escribir_registro()
        print(f"\nRegistro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

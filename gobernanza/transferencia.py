# Registro de mi prueba de transferencia.
#
# Una persona que no conoce el proyecto lo pone en marcha usando solo el README y docs/api.md, y se anota cada
# vez que se detiene o tiene que adivinar. Aqui guardo lo que paso, no lo que quise decir.
#
# Sin companero disponible, esta es una autorrevision: sigo los documentos al pie de la letra sobre una copia
# limpia del proyecto, en Windows PowerShell 5.1 y con un entorno virtual nuevo, y los comandos los ejecuta un
# script. Los tiempos son reales. Las preguntas al autor no se pueden medir porque autor y lector son la misma
# persona: las registro en 0 y lo digo en el METODO.

LECTOR = "Pablo Ducaud (autorrevision), en Windows 11 con PowerShell 5.1"
METODO = (
    "Sin companero disponible. Cada pasada sigue README.md y docs/api.md al pie de la letra sobre una copia "
    "limpia del proyecto, con un entorno virtual nuevo, y los comandos los ejecuta un script. Los tiempos son "
    "reales. Las preguntas al autor no se pueden medir porque autor y lector son la misma persona: se registran "
    "en 0. Esta prueba no reemplaza a un lector distinto."
)
META = {"minutos": 30, "preguntas": 0}
CAUSAS = ("documentacion", "entorno", "expectativa", "producto")
ESTADOS = ("resuelta", "declarada")

PASADAS = [
    {"numero": 1, "minutos": 6.5, "preguntas_al_autor": 0, "llego_a_respuesta": True,
     "nota": "6.3 min de instalacion y 0.2 min de las cinco tareas"},
    {"numero": 2, "minutos": 9.4, "preguntas_al_autor": 0, "llego_a_respuesta": True,
     "nota": "9.0 min de instalacion (el equipo estaba ocupado con otras pruebas) y 0.4 min de las cinco tareas; "
     "sin observaciones nuevas"},
]

OBSERVACIONES = [
    {
        "id": "T-01",
        "pasada": 1,
        "momento": "consultar el plazo (tarea 2)",
        "que_paso": "Pegue el primer bloque de E-02 de docs/api.md, un curl con barras invertidas, en PowerShell "
        "y fallo: \"No se encuentra ningun parametro de posicion que acepte el argumento\". El bloque de "
        "Python que va debajo si funciono.",
        "pregunto": False,
        "causa": "entorno",
        "arreglo": "Una nota al inicio de docs/api.md dice que los bloques de curl son para macOS, Linux y Git "
        "Bash y que en PowerShell se use el de Python.",
        "verificacion": ("docs/api.md", "Los bloques de curl"),
        "estado": "resuelta",
    },
    {
        "id": "T-02",
        "pasada": 1,
        "momento": "hacer preguntas (tarea 5)",
        "que_paso": "Pregunte en ingles, \"What is the rule for charging the same exam twice?\", y la respuesta "
        "fue \"No encuentro esa informacion\".",
        "pregunto": False,
        "causa": "producto",
        "arreglo": "Se declara como limitacion: el motor simulado solo reconoce palabras clave en espanol.",
        "ref": "LIM-06",
        "estado": "declarada",
    },
    {
        "id": "T-03",
        "pasada": 1,
        "momento": "hacer preguntas (tarea 5)",
        "que_paso": "Pregunte \"Se puede cobrar dos veces la internacion del mismo dia?\" y la respuesta fue "
        "\"No encuentro\": internacion no es una palabra clave aunque el corpus trata ese tema.",
        "pregunto": False,
        "causa": "producto",
        "arreglo": "Es la misma limitacion: el motor simulado no entiende sinonimos.",
        "ref": "LIM-06",
        "estado": "declarada",
    },
    {
        "id": "T-04",
        "pasada": 1,
        "momento": "hacer preguntas (tarea 5)",
        "que_paso": "No habia forma de saber que temas puede responder el servicio ni con que palabras, asi que "
        "no supe si los dos \"No encuentro\" eran un fallo o lo esperado.",
        "pregunto": False,
        "causa": "documentacion",
        "arreglo": "docs/api.md lista, en la operacion /consulta, los documentos y las palabras que activa cada "
        "uno, y dice que el motor real no se ha medido con otros idiomas.",
        "verificacion": ("docs/api.md", "Que temas reconoce el motor simulado"),
        "estado": "resuelta",
    },
]

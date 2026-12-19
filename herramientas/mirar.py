# Muestro la respuesta del servicio a una peticion, en memoria y con el motor simulado.
#
# Uso:
#     python -m herramientas.mirar GET /salud
#     python -m herramientas.mirar POST /consulta "{\"pregunta\": \"Hola?\"}"
#     python -m herramientas.mirar POST /consulta --pregunta "texto de la pregunta"
# El cuerpo es JSON y admite escapes como \u0301. Con --pregunta evito las comillas del JSON,
# que PowerShell 5.1 deforma al pasarlas a un programa.
import json
import os
import sys

os.environ["MODO_SIMULADO"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from servicio.main import app  # noqa: E402


def main(argumentos):
    if len(argumentos) < 2:
        print(__doc__)
        return 2
    metodo, ruta = argumentos[0].upper(), argumentos[1]
    cuerpo = None
    if len(argumentos) > 3 and argumentos[2] == "--pregunta":
        # decodifico los escapes \uXXXX (como JSON) para poder escribir una tilde suelta sin armar el JSON
        texto = argumentos[3].replace('"', '\\"')
        cuerpo = {"pregunta": json.loads('"' + texto + '"')}
    elif len(argumentos) > 2:
        cuerpo = json.loads(argumentos[2])
    r = TestClient(app, raise_server_exceptions=False).request(metodo, ruta, json=cuerpo)
    print(f"estado {r.status_code}")
    print(json.dumps(r.json(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

# Ejecuto mi tabla de casos desde fuera: un cliente HTTP real contra el servicio en marcha.
# Uso (desde la raiz, con el servicio arrancado):  python -m herramientas.cliente_externo [url_base]
import sys

import httpx2

from evaluacion.casos import CASOS, ejecutar_caso


def main(base_url):
    # compruebo primero que el servicio responde, para no llenar la pantalla de errores
    with httpx2.Client(base_url=base_url, timeout=5) as chk:
        res = chk.get("/salud")
        if res.status_code != 200:
            print(f"El servicio respondio con estado {res.status_code} en /salud.")
            return False
    cumplidos = 0
    with httpx2.Client(base_url=base_url, timeout=30) as cliente:
        for caso in CASOS:
            ok, estado, _ = ejecutar_caso(cliente, caso)
            veredicto = "PASA " if ok else "FALLA"
            print(
                f"{veredicto} {caso['id']} {caso['metodo']} {caso['ruta']} "
                f"-> esperado {caso['estado']}, obtenido {estado}"
            )
            cumplidos += 1 if ok else 0
    print(f"\n{cumplidos} de {len(CASOS)} casos cumplidos")
    return cumplidos == len(CASOS)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    try:
        resultado = main(base)
    except httpx2.ConnectError:
        sys.exit(f"No se pudo conectar a {base}. Arranca el servicio.")
    sys.exit(0 if resultado else 1)

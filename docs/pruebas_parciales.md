# Plan de pruebas parciales

Cada componente de la cadena (ver `servicio/cadena.py`) se prueba solo, sin red, sin clave y sin Docker. La columna "Detectado" refleja lo que mostró `verificacion/verificar_defectos.py` al introducir el defecto en una copia del proyecto (18-12-2026).

| Componente | Entrada | Salida | Doble | Archivo | Defecto introducido | Detectado |
|---|---|---|---|---|---|---|
| validar_pregunta | pregunta (texto) | nada, o IntentoDeInyeccionError sin repetir la pregunta | ninguno | tests/parciales/test_seguridad.py | la detección de patrones se desactiva (if False) | sí |
| filtrar_fragmentos | lista de fragmentos | (fragmentos limpios, cantidad descartada) | fragmentos escritos a mano | tests/parciales/test_filtro.py | no descarta nada (limpios = list(fragmentos)) | sí |
| buscar (recuperar) | pregunta (texto) | lista de {fuente, texto} | ninguno para el simulado; índice falso para el de Chroma | tests/parciales/test_recuperar.py | clave "texto" renombrada a "contenido" | sí |
| construir_prompt | pregunta y fragmentos | prompt con dos mensajes: system y human | fragmentos escritos a mano | tests/parciales/test_prompt.py | el prompt pierde el contexto | sí |
| generar (modelo) | prompt | texto de la respuesta | prompts escritos a mano y modelo de chat falso | tests/parciales/test_modelo.py | devuelve un diccionario en lugar de un texto | sí |
| empaquetar | texto y fragmentos | pareja (texto, fuentes citadas sin repetir) | fragmentos escritos a mano | tests/parciales/test_empaquetar.py | repite las fuentes (if True) | sí |
| configuración | variables de entorno | entorno, clave y estado del modelo | monkeypatch con valores falsos | tests/parciales/test_config.py | pedir la clave sin tenerla ya no falla (if False) | sí |

## Cómo repetir cada comprobación

Desde la raíz del repositorio, con el entorno de Python activo:

```
python -m verificacion.verificar_defectos servicio/seguridad.py 'if detectar_inyeccion(pregunta):' 'if False:' tests/parciales/test_seguridad.py
python -m verificacion.verificar_defectos servicio/cadena.py 'if fuente not in fuentes:' 'if True:' tests/parciales/test_empaquetar.py
python -m verificacion.verificar_defectos servicio/config.py 'if not clave:' 'if False:' tests/parciales/test_config.py
```

Los otros cuatro defectos llevan comillas dobles dentro del texto, así que en PowerShell conviene llamarlos desde Python con la función `main` de `verificacion/verificar_defectos.py`, pasando los cuatro textos como cadenas.

## Qué se observó

- El defecto del buscador (renombrar `texto`) solo lo detectó la prueba de contrato: las otras pruebas del buscador comparan la `fuente`, que no cambió. Sin esa prueba el defecto habría llegado a `construir_prompt`.
- Los defectos de `validar_pregunta` y de la configuración los detectaron varias pruebas a la vez, y en los dos casos la prueba de contrato fue una de ellas.
- Las pruebas de cadena y de contratos de frontera (`tests/parciales/test_cadena.py` y `tests/parciales/test_contratos.py`) completan el plan: comprueban que los componentes se entienden entre sí.

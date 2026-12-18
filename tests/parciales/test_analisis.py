# Pruebas parciales del motor de analisis de una cuenta (RF-04). Lo esperado sale de los documentos de corpus/,
# no de lo que el motor devuelve: cada prueba cita la regla que comprueba.
from servicio.analisis import analizar
from servicio.esquemas import Prestacion


def linea(nombre, fecha="01-12-2026", hora=None, cantidad=1):
    return Prestacion(nombre=nombre, fecha=fecha, hora=hora, cantidad=cantidad)


def niveles(prestaciones):
    return [h["nivel_riesgo"] for h in analizar(prestaciones)[1]]


def test_misma_prestacion_fecha_y_hora_es_riesgo_alto():
    # regla_misma_hora.md: dos lineas de "Hemograma 10:00"
    cantidad, hallazgos = analizar([linea("Hemograma", hora="10:00"), linea("Hemograma", hora="10:00")])
    assert cantidad == 2
    assert hallazgos[0]["nivel_riesgo"] == "alto"
    assert hallazgos[0]["items"] == [1, 2]
    assert hallazgos[0]["regla"] == "regla_misma_hora.md"


def test_nombres_equivalentes_el_mismo_dia_es_riesgo_medio():
    # CA-05 de la ficha y nombres_equivalentes.md
    assert niveles([linea("Hemograma"), linea("Recuento sanguíneo completo")]) == ["medio"]
    assert niveles([linea("Radiografía de tórax"), linea("Rx tórax")]) == ["medio"]


def test_el_mismo_examen_en_fechas_distintas_no_es_duplicado():
    # fechas_distintas.md: se compara la fecha antes que el nombre
    assert niveles([linea("Radiografía de columna", "12-03-2026"), linea("Radiografía de columna", "13-03-2026")]) == []


def test_tres_prestaciones_distintas_no_dan_hallazgos():
    # CA-06 de la ficha
    cuenta = [linea("Hemograma"), linea("Radiografía de tórax"), linea("Consulta médica", "02-12-2026")]
    assert analizar(cuenta) == (3, [])


def test_un_medicamento_en_horarios_distintos_son_dosis_validas():
    # medicamentos_dosis.md: Paracetamol 1 g a las 08:00 y a las 14:00
    assert niveles([linea("Paracetamol 1 g", hora="08:00"), linea("Paracetamol 1 g", hora="14:00")]) == []


def test_un_medicamento_con_misma_dosis_y_misma_hora_es_duplicado():
    assert niveles([linea("Paracetamol 1 g", hora="08:00"), linea("Paracetamol 1 g", hora="08:00")]) == ["alto"]


def test_dos_dias_cama_en_la_misma_fecha_son_riesgo_alto():
    # dia_cama.md, aunque el servicio sea distinto
    assert niveles([linea("Día cama UCI"), linea("Día cama medicina")]) == ["alto"]


def test_sesiones_a_menos_de_cuatro_horas_son_duplicado_medio():
    # ventana_kinesiologia.md: 10:00 y 12:00 es duplicado de riesgo medio
    assert niveles([linea("Kinesiología", hora="10:00"), linea("Kinesiología", hora="12:00")]) == ["medio"]


def test_limite_de_la_ventana_exactamente_cuatro_horas_es_valido():
    # "la ventana es estricta": 10:00 y 14:00 no cuentan; 10:00 y 13:59 si
    assert niveles([linea("Kinesiología", hora="10:00"), linea("Kinesiología", hora="14:00")]) == []
    assert niveles([linea("Kinesiología", hora="10:00"), linea("Kinesiología", hora="13:59")]) == ["medio"]


def test_insumo_repetido_con_misma_cantidad_y_hora_es_riesgo_bajo():
    # insumos_repetidos.md
    cuenta = [linea("Guantes", hora="09:00", cantidad=2), linea("Guantes", hora="09:00", cantidad=2)]
    assert niveles(cuenta) == ["bajo"]


def test_insumo_con_otra_cantidad_no_es_duplicado():
    cuenta = [linea("Jeringa 5 ml", hora="09:00", cantidad=1), linea("Jeringa 5 ml", hora="09:00", cantidad=3)]
    assert niveles(cuenta) == []


def test_misma_prestacion_sin_hora_queda_como_riesgo_medio():
    assert niveles([linea("Ecografía abdominal"), linea("Ecografía abdominal")]) == ["medio"]


def test_los_hallazgos_salen_con_el_riesgo_alto_primero():
    cuenta = [linea("Guantes", hora="09:00"), linea("Guantes", hora="09:00"),
              linea("Hemograma", hora="10:00"), linea("Hemograma", hora="10:00")]
    assert niveles(cuenta) == ["alto", "bajo"]


def test_tres_lineas_iguales_se_agrupan_en_un_solo_hallazgo():
    cuenta = [linea("Hemograma", hora="10:00")] * 3
    _, hallazgos = analizar(cuenta)
    assert len(hallazgos) == 1
    assert hallazgos[0]["items"] == [1, 2, 3]


def test_mayusculas_y_tildes_no_cambian_el_resultado():
    assert niveles([linea("HEMOGRAMA", hora="10:00"), linea("hemograma", hora="10:00")]) == ["alto"]


def test_contrato_cada_hallazgo_trae_sus_cuatro_campos():
    _, hallazgos = analizar([linea("Hemograma", hora="10:00"), linea("Hemograma", hora="10:00")])
    for h in hallazgos:
        assert set(h) == {"items", "nivel_riesgo", "motivo", "regla"}
        assert h["nivel_riesgo"] in ("alto", "medio", "bajo")
        assert all(isinstance(i, int) for i in h["items"])
        assert h["regla"].endswith(".md")


def test_la_fecha_se_lee_como_dd_mm_aaaa():
    p = Prestacion(nombre="Hemograma", fecha="05-12-2026")
    assert (p.fecha.day, p.fecha.month, p.fecha.year) == (5, 12, 2026)


def test_otros_formatos_de_fecha_se_rechazan():
    import pytest
    from pydantic import ValidationError

    for fecha in ("2026-12-05", "5-12-2026", "05/12/2026", "31-02-2026", "05-13-2026", "hoy"):
        with pytest.raises(ValidationError):
            Prestacion(nombre="Hemograma", fecha=fecha)


def test_contrato_el_error_de_fecha_no_repite_lo_recibido():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError) as error:
        Prestacion(nombre="Hemograma", fecha="2026-12-05")
    assert "2026-12-05" not in str(error.value.errors()[0]["msg"])
    assert "dd-mm-aaaa" in error.value.errors()[0]["msg"]

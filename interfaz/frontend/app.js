// Logica de la pagina. Todo el contenido que viene del archivo o de la API se escribe con textContent, nunca como HTML.
// Cada seccion se guarda en la direccion (#analisis, #consulta): asi el boton Volver y la flecha del navegador
// regresan a la seccion anterior sin perder lo que ya se mostro.

function el(etiqueta, texto, clase) {
  const nodo = document.createElement(etiqueta);
  if (texto !== undefined && texto !== null) nodo.textContent = texto;
  if (clase) nodo.className = clase;
  return nodo;
}

const SECCIONES = ["portada", "analisis", "consulta"];

const ZONA_INICIAL = document.getElementById("zona").textContent;
// cada analisis lleva un numero: si vuelvo a la portada mientras uno esta en curso, su resultado ya no se pinta
let analisisActual = 0;

// al volver a la portada dejo las dos secciones como nuevas, para que al entrar otra vez no se vea lo anterior
function limpiar() {
  analisisActual++;
  document.getElementById("resultado").replaceChildren();
  const zona = document.getElementById("zona");
  zona.textContent = ZONA_INICIAL;
  zona.classList.remove("cargada");
  document.getElementById("conversacion").replaceChildren();
  document.getElementById("pregunta").value = "";
}

function pintarSeccion() {
  const pedida = location.hash.replace("#", "");
  const seccion = SECCIONES.includes(pedida) ? pedida : "portada";
  if (seccion === "portada") limpiar();
  for (const id of SECCIONES) document.getElementById(id).hidden = id !== seccion;
  window.scrollTo(0, 0);
}

function ir(seccion) {
  if (location.hash.replace("#", "") === seccion) return;
  location.hash = seccion === "portada" ? "" : seccion;
}

window.addEventListener("hashchange", pintarSeccion);
document.querySelectorAll("[data-ir]").forEach(b => b.addEventListener("click", () => ir(b.dataset.ir)));

function mostrarError(contenedor, datos) {
  contenedor.replaceChildren(el("div", datos.mensaje || "Ocurrió un error inesperado.", "error"));
}

// ---- Analizar cuenta ----
async function leerArchivo(archivo) {
  // Excel en Windows suele guardar en Windows-1252; si no es UTF-8 valido, lo leo asi
  const bytes = await archivo.arrayBuffer();
  try { return new TextDecoder("utf-8", { fatal: true }).decode(bytes); }
  catch { return new TextDecoder("windows-1252").decode(bytes); }
}

const entradaArchivo = document.getElementById("archivo");
document.getElementById("elegir").addEventListener("click", () => entradaArchivo.click());
entradaArchivo.addEventListener("change", async () => {
  if (!entradaArchivo.files.length) return;
  const archivo = entradaArchivo.files[0];
  marcarZona("Archivo cargado: " + archivo.name);
  await analizar(await leerArchivo(archivo), archivo.name);
  entradaArchivo.value = "";
});
document.getElementById("ejemplo").addEventListener("click", async () => {
  marcarZona("Se muestran los resultados de la cuenta médica precargada, para conocer el contenido puedes descargar el ejemplo.");
  const r = await fetch("/ejemplo.csv");
  await analizar(await r.text(), "cuenta de ejemplo precargada");
});

function marcarZona(texto) {
  const zona = document.getElementById("zona");
  zona.textContent = texto;
  zona.classList.add("cargada");
}

async function analizar(texto, nombre) {
  const numero = ++analisisActual;
  const resultado = document.getElementById("resultado");
  // borro el resultado anterior de inmediato, para que se note que esta es otra cuenta
  resultado.replaceChildren(el("p", "Analizando " + nombre + "...", "analizando"));
  let r, datos;
  try {
    r = await fetch("/analizar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ csv: texto }) });
    datos = await r.json();
  } catch {
    datos = { mensaje: "No se pudo contactar al servicio." };
  }
  if (numero !== analisisActual) return;  // el usuario ya salio de la seccion o pidio otro analisis
  if (!r || !r.ok) return mostrarError(resultado, datos);
  pintarAnalisis(resultado, datos, nombre);
}

function pintarAnalisis(contenedor, datos, nombre) {
  const { prestaciones, hallazgos } = datos;
  const partes = [];
  const hora = new Date().toLocaleTimeString("es-CL", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  partes.push(el("p", "Cuenta analizada: " + nombre + " · " + hora, "cuenta-analizada"));
  const altos = hallazgos.filter(h => h.nivel_riesgo === "alto").length;
  const texto = hallazgos.length === 0
    ? `Sin posibles duplicados en ${prestaciones.length} prestaciones.`
    : `${hallazgos.length} posible(s) duplicado(s) en ${prestaciones.length} prestaciones (${altos} de riesgo alto). Una persona debe revisarlos antes de anular.`;
  partes.push(el("p", texto, "resumen"));

  if (hallazgos.length) {
    const tabla = el("table");
    const cabeza = el("tr");
    for (const t of ["Riesgo", "Líneas", "Prestaciones", "Motivo", "Regla", ""]) cabeza.append(el("th", t));
    tabla.append(cabeza);
    for (const h of hallazgos) {
      const fila = el("tr");
      const riesgo = el("td");
      riesgo.append(el("span", h.nivel_riesgo, "riesgo " + h.nivel_riesgo));
      const nombres = h.items.map(i => {
        const p = prestaciones[i - 1];
        return `${p.nombre} x${p.cantidad} (${p.fecha}${p.hora ? " " + p.hora : ""})`;
      }).join("\n");
      const celdaNombres = el("td", nombres);
      celdaNombres.style.whiteSpace = "pre-line";
      const accion = el("td");
      fila.append(riesgo, el("td", h.items.join(", ")), celdaNombres, el("td", h.motivo), el("td", h.regla), accion);
      tabla.append(fila);
      if (h.pregunta) {
        // la explicacion de la regla se despliega en una fila debajo de este hallazgo, no en la otra seccion
        const filaRespuesta = el("tr", null, "fila-respuesta");
        filaRespuesta.hidden = true;
        const celda = el("td");
        celda.colSpan = 6;
        filaRespuesta.append(celda);
        tabla.append(filaRespuesta);
        const b = el("button", "¿Por qué?", "porque");
        b.addEventListener("click", async () => {
          if (!filaRespuesta.hidden && celda.childElementCount) {
            filaRespuesta.hidden = true;  // un segundo clic la oculta
            b.textContent = "¿Por qué?";
            return;
          }
          filaRespuesta.hidden = false;
          if (await preguntar(h.pregunta, celda)) b.textContent = "Ocultar";
        });
        accion.append(b);
      }
    }
    partes.push(tabla);
  }

  const detalle = el("details");
  detalle.append(el("summary", `Ver las ${prestaciones.length} prestaciones leídas`));
  const lista = el("table");
  const cabeza = el("tr");
  for (const t of ["Línea", "Nombre", "Fecha", "Hora", "Cantidad"]) cabeza.append(el("th", t));
  lista.append(cabeza);
  prestaciones.forEach((p, i) => {
    const fila = el("tr");
    fila.append(el("td", String(i + 1)), el("td", p.nombre), el("td", p.fecha), el("td", p.hora || "-"), el("td", String(p.cantidad)));
    lista.append(fila);
  });
  detalle.append(lista);
  partes.push(detalle);
  // el bloque nuevo aparece con una animacion corta, asi se nota que cambio el resultado
  const bloque = el("div", null, "aparece");
  bloque.append(...partes);
  contenedor.replaceChildren(bloque);
  bloque.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ---- Consultar hallazgos ----
// temas de las preguntas sugeridas: los muestro cuando una pregunta queda sin fuente, para orientar
let temas = [];

async function cargarSugeridas() {
  const r = await fetch("/preguntas");
  const contenedor = document.getElementById("sugeridas");
  const sugeridas = await r.json();
  temas = sugeridas.map(s => s.tema.toLowerCase());
  // cada tema es un boton corto; la pregunta completa se ve al pasar el mouse y aparece en el chat al enviarla
  for (const s of sugeridas) {
    const b = el("button", s.tema, "chip");
    b.title = s.pregunta;
    b.addEventListener("click", () => preguntar(s.pregunta));
    contenedor.append(b);
  }
}

document.getElementById("formulario").addEventListener("submit", evento => {
  evento.preventDefault();
  const campo = document.getElementById("pregunta");
  const texto = campo.value.trim();
  if (!texto) return;
  campo.value = "";
  preguntar(texto);
});

// las citas [1], [2] son para el modelo y las fuentes se muestran aparte con su nombre; ademas quito las marcas
// de formato que a veces agrega Gemini (**negrita**, listas con *) para que se lean como texto normal
// Gemini a veces empieza con "Basándose exclusivamente en el contexto proporcionado:" o "Según el contexto
// proporcionado,": para quien lee no hay ningun "contexto", hay reglas. Quito esa entrada y nombro las reglas.
const ENTRADA_CONTEXTO = /^\s*(bas[aá]ndo(me|se)|seg[uú]n|de acuerdo (con|a)|con base en|en base a)\s+((exclusivamente|[uú]nicamente|solo|s[oó]lo)\s+)?(en\s+)?(el\s+|al\s+)?contexto(\s+(proporcionado|entregado|dado|disponible))?\s*[:,]\s*/i;

function sinContexto(texto) {
  const limpio = texto.replace(ENTRADA_CONTEXTO, "");
  return (limpio.charAt(0).toUpperCase() + limpio.slice(1))
    .replace(/\bdel contexto proporcionado\b/gi, "de las reglas")
    .replace(/\bal contexto proporcionado\b/gi, "a las reglas")
    .replace(/\bel contexto proporcionado\b/gi, "las reglas");
}

function textoLegible(texto) {
  return sinContexto(texto
    .replace(/\s*\[\d+\]/g, "")
    .replace(/\*\*(.+?)\*\*/g, "$1")
    .replace(/^\s*[*-]\s+/gm, "• ")
    .trim());
}

// mientras una pregunta espera respuesta no acepto otra: Gemini tarda unos segundos y un segundo clic
// enviaba la misma pregunta dos veces
let esperando = false;

function bloquearPreguntas(bloquear) {
  esperando = bloquear;
  document.querySelectorAll("#sugeridas .chip, #formulario button, #resultado .porque").forEach(b => { b.disabled = bloquear; });
  document.getElementById("pregunta").disabled = bloquear;
}

// pregunto y muestro solo esta pregunta con su respuesta en el contenedor: la anterior se reemplaza, no se acumula.
// Sin contenedor, la respuesta va a la seccion Consultar hallazgos. Devuelvo true si se hizo la pregunta.
async function preguntar(texto, contenedor) {
  if (esperando) return false;
  bloquearPreguntas(true);
  try {
    await responder(texto, contenedor || document.getElementById("conversacion"));
    return true;
  } finally {
    bloquearPreguntas(false);
  }
}

async function responder(texto, contenedor) {
  const respuesta = el("div", "Buscando en las reglas...", "mensaje agente aparece");
  contenedor.replaceChildren(el("div", texto, "mensaje usuario aparece"), respuesta);
  respuesta.scrollIntoView({ behavior: "smooth", block: "nearest" });
  let r, datos;
  try {
    r = await fetch("/preguntar?texto=" + encodeURIComponent(texto));
    datos = await r.json();
  } catch {
    respuesta.textContent = "No se pudo contactar al servicio.";
    return;
  }
  if (!r.ok) {
    respuesta.textContent = datos.mensaje || "Ocurrió un error inesperado.";
    respuesta.classList.add("error");
    return;
  }
  respuesta.textContent = textoLegible(datos.respuesta);
  if (datos.ayuda) return;  // la ayuda la escribe la interfaz, no sale de un documento de reglas
  if (datos.fuentes.length) {
    respuesta.append(el("div", "Fuente: " + datos.fuentes.join(", "), "fuentes"));
  } else {
    respuesta.append(el("div", "Sin fuente: las reglas no cubren esta pregunta.", "fuentes"));
    if (temas.length) respuesta.append(el("div", "Puedo responder sobre: " + temas.join(", ") + ".", "fuentes"));
  }
  respuesta.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// "gemini-3.6-flash" se muestra como "Gemini 3.6 Flash"
function nombreModelo(id) {
  return id.split("-").map(p => p.charAt(0).toUpperCase() + p.slice(1)).join(" ");
}

async function mostrarMotor() {
  try {
    const r = await fetch("/motor");
    if (!r.ok) return;
    const { motor, modelo } = await r.json();
    document.getElementById("estado-motor").textContent =
      motor === "real" ? "Motor: " + (modelo ? nombreModelo(modelo) : "Gemini") : "Motor: simulado (sin Gemini)";
    document.getElementById("aviso-motor").hidden = motor !== "simulado";
  } catch { /* si la API no responde, cada consulta lo dira */ }
}

pintarSeccion();
cargarSugeridas();
mostrarMotor();

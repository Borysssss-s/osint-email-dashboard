const $ = (id) => document.getElementById(id);

let ultimosResultados = [];   // filas ya normalizadas para exportar
let ultimoObjetivo = "";

// ---------- Consola (SSE) ----------

function escribirConsola(texto) {
  const linea = document.createElement("div");
  linea.textContent = texto; // textContent: nunca interpreta HTML
  $("consola").appendChild(linea);
  $("consola").scrollTop = $("consola").scrollHeight;
}

function conectarStream() {
  const stream = new EventSource("/api/v1/stream");
  stream.onmessage = (event) => {
    const evento = JSON.parse(event.data);
    escribirConsola(`[${evento.kind}] ${evento.message}`);
  };
  stream.onerror = () => escribirConsola("[aviso] conexión con el stream perdida, reintentando...");
}

// ---------- Resultados ----------

function pintarFilas(filas) {
  const cuerpo = $("resultados");
  cuerpo.replaceChildren();
  for (const fila of filas) {
    const tr = document.createElement("tr");
    tr.className = "border-t border-slate-800";
    for (const valor of [fila.source, fila.status, fila.http_status ?? "-"]) {
      const td = document.createElement("td");
      td.className = "py-2";
      td.textContent = String(valor);
      tr.appendChild(td);
    }
    cuerpo.appendChild(tr);
  }
}

function mostrarAviso(texto) {
  const aviso = $("aviso");
  aviso.textContent = texto;
  aviso.classList.toggle("hidden", !texto);
}

// ---------- Ejecución ----------

const RUTAS = {
  emails: { url: "/api/v1/emails/enumerate", cuerpo: (t) => ({ email: t }) },
  usernames: { url: "/api/v1/usernames/check", cuerpo: (t) => ({ username: t }) },
  passwords: { url: "/api/v1/passwords/check", cuerpo: (t) => ({ password: t }) },
};

function normalizarRespuesta(modulo, datos) {
  if (modulo === "passwords") {
    return [{
      module: "passwords",
      source: "Pwned Passwords",
      status: datos.exposed ? "exposed" : "clean",
      http_status: null,
      count: datos.count,
      detail: null,
      url: null,
    }];
  }
  return datos.results.map((r) => ({
    module: modulo,
    source: r.site ?? r.platform,
    status: r.status,
    http_status: r.http_status,
    count: null,
    detail: r.detail,
    url: r.url ?? null,
  }));
}

async function ejecutar() {
  const modulo = $("modulo").value;
  const objetivo = $("objetivo").value.trim();
  if (!objetivo) return mostrarAviso("Introduce un objetivo.");

  mostrarAviso("");
  escribirConsola(`[sistema] consultando ${modulo}...`);

  const respuesta = await fetch(RUTAS[modulo].url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(RUTAS[modulo].cuerpo(objetivo)),
  });

  if (!respuesta.ok) {
    const error = await respuesta.json().catch(() => ({}));
    const detalle = Array.isArray(error.detail)
      ? error.detail.map((e) => e.msg).join("; ")
      : error.detail;
    // No mostramos el objetivo en el aviso: podría ser una contraseña.
    return mostrarAviso(`Error ${respuesta.status}: ${detalle ?? "petición rechazada"}`);
  }

  const datos = await respuesta.json();
  ultimoObjetivo = modulo === "passwords" ? "" : objetivo;
  ultimosResultados = normalizarRespuesta(modulo, datos);
  pintarFilas(ultimosResultados);
}

// ---------- Exportación ----------

async function exportar(formato) {
  if (!ultimosResultados.length) return mostrarAviso("No hay resultados que exportar.");

  const respuesta = await fetch("/api/v1/export", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      format: formato,
      target: ultimoObjetivo || null,
      rows: ultimosResultados,
    }),
  });

  if (!respuesta.ok) return mostrarAviso(`Error al exportar: ${respuesta.status}`);

  const blob = await respuesta.blob();
  const url = URL.createObjectURL(blob);
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = formato === "json" ? "reporte.json" : "reporte.csv";
  enlace.click();
  URL.revokeObjectURL(url);
}

// ---------- Arranque ----------

$("ejecutar").addEventListener("click", ejecutar);
$("objetivo").addEventListener("keydown", (e) => {
  if (e.key === "Enter") ejecutar();
});
$("exportar-json").addEventListener("click", () => exportar("json"));
$("exportar-csv").addEventListener("click", () => exportar("csv"));

conectarStream();
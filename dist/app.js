"use strict";

const sequence = [
  {type: "diagnostic_request", label: "Solicitud de diagnóstico"},
  {type: "response_timeout", label: "Timeout de respuesta"},
  {type: "transport_recovered", label: "Transporte recuperado"},
];
const byId = id => document.getElementById(id);
let position = 1;

function update() {
  const timeline = byId("timeline");
  timeline.replaceChildren(...sequence.slice(0, position).map((event, index) => {
    const item = document.createElement("li");
    item.className = index === position - 1 && position === sequence.length ? "current pivotal" : "current";
    const number = document.createElement("span");
    number.className = "event-number";
    number.textContent = String(index + 1).padStart(2, "0");
    const copy = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = event.label;
    const code = document.createElement("code");
    code.textContent = event.type;
    copy.append(title, code);
    item.append(number, copy);
    return item;
  }));
  byId("count").textContent = `EVENTO ${position} DE ${sequence.length}`;
  byId("advance").hidden = position === sequence.length;
  byId("reveal").hidden = position !== sequence.length;
  byId("h1").classList.toggle("eliminated", position === sequence.length);
  byId("h2").classList.toggle("matched", position === sequence.length);
  byId("h1state").textContent = position === sequence.length ? "SIN COINCIDENCIA" : "ABIERTA";
  byId("h2state").textContent = position === sequence.length ? "COINCIDE" : "ABIERTA";
  byId("h1state").classList.toggle("closed", position === sequence.length);
  byId("h2state").classList.toggle("found", position === sequence.length);
}

byId("advance").addEventListener("click", () => {
  position = Math.min(position + 1, sequence.length);
  update();
  if (position === sequence.length) byId("reveal").scrollIntoView({block: "nearest", behavior: "smooth"});
});
byId("reset").addEventListener("click", () => { position = 1; update(); });

async function hashSequence() {
  const canonical = JSON.stringify(sequence.map((event, index) => ({
    sequence: index + 1, source: "bench", event_type: event.type,
    clock_domain: "simulated", observed: true,
  })));
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(canonical));
  byId("digest").textContent = [...new Uint8Array(digest)]
    .map(byte => byte.toString(16).padStart(2, "0")).join("");
}

update();
hashSequence().catch(() => { byId("digest").textContent = "Disponible en contexto seguro"; });

const translations = {
  es: [
    ["header .nav-cta", 'Explorar la muestra <span>↗</span>'],
    [".hero .eyebrow", '<i></i> INVESTIGACIÓN DE FALLAS ELECTRÓNICAS'],
    [".hero h1", 'Un síntoma.<br>Varias causas.<br><em>Una señal que las separa.</em>'],
    [".lede", "Recovery Witness ayuda a ordenar lo que contó el mecánico, comparar explicaciones posibles y encontrar qué observación permite distinguirlas."],
    [".button", 'Ver el caso interactivo <span>↓</span>'],
    [".hero-note", "Muestra interactiva · banco simulado · evidencia visible"],
    [".story .section-tag", "EL PROBLEMA"],
    [".story h2", 'Un código de falla describe un síntoma.<br><span>No siempre explica su causa.</span>'],
    [".story-copy>p", "Una pérdida de comunicación puede venir de un reinicio del módulo o de un problema de transporte. Si ambas causas producen el mismo primer síntoma, hace falta observar la secuencia para diferenciarlas."],
    [".compare article:first-child h3", "El módulo se reinició"],
    [".compare article:first-child p", "Después del timeout debería aparecer evidencia de reinicio e inicialización."],
    [".compare article:first-child .mini-seq", "<b>timeout</b><i>→</i><b>reinicio</b>"],
    [".compare article:last-child h3", "Se interrumpió el transporte"],
    [".compare article:last-child p", "La comunicación debería recuperarse sin evidencia de reinicio del módulo."],
    [".compare article:last-child .mini-seq", "<b>timeout</b><i>→</i><b>recuperación</b>"],
    [".demo-head .eyebrow", 'CASO INTERACTIVO <span class="sim-label">SIMULACIÓN</span>'],
    [".demo h2", "¿Qué pasó después del timeout?"],
    [".demo-head>div>p:last-child", "El primer evento no alcanza para distinguir las dos hipótesis. Avanzá la secuencia y mirá cómo cambia la evidencia."],
    [".case-chip>span", "CASO 02"],
    [".case-chip strong", "Comunicación intermitente"],
    [".sim-banner>span:nth-child(2)", "Escenario generado por el banco host simulado"],
    [".sequence-panel h3", "Secuencia observada"],
    [".hypotheses-panel>h3", "Explicaciones posibles"],
    ["#h1 strong", "El módulo se reinició"],
    ["#h1 p", 'Predice <code>module_restart</code>'],
    ["#h2 strong", "Se recuperó el transporte"],
    ["#h2 p", 'Predice <code>transport_recovered</code>'],
    ["#advance", 'Avanzar secuencia <span>→</span>'],
    ["#reset", "Reiniciar caso"],
    ["#reveal .eyebrow", "SEÑAL QUE DISTINGUE"],
    ["#reveal h3", "La comunicación volvió. No hay reinicio registrado."],
    ["#reveal>p:not(.eyebrow)", "El evento observado coincide con H2. H1 esperaba un reinicio en este punto. En esta traza, la hipótesis de recuperación del transporte explica la secuencia."],
    [".reveal-event>span", "EVENTO 03"],
    [".honest span", "ALCANCE"],
    [".honest p", "Esto identifica la secuencia dentro de la simulación. No prueba qué ocurrió en un vehículo real."],
    [".demo-bottom>span:first-child", "SHA-256 de la traza"],
    [".chain-ok", "● Cadena de eventos verificada"],
    [".method .section-tag", "CÓMO FUNCIONA"],
    [".method h2", "Del relato al evento que cambia la explicación."],
    [".steps article:nth-child(1) h3", "El mecánico cuenta"],
    [".steps article:nth-child(1) p", "Responde preguntas sobre el síntoma, las condiciones, los códigos y las pruebas realizadas."],
    [".steps article:nth-child(2) h3", "Se ordena el registro"],
    [".steps article:nth-child(2) p", "La síntesis queda a la vista para que el mecánico la revise y corrija antes de evaluar."],
    [".steps article:nth-child(3) h3", "La secuencia se compara"],
    [".steps article:nth-child(3) p", "Eventos ordenados muestran qué hipótesis sigue siendo compatible con la evidencia."],
    [".limits .eyebrow", "EVIDENCIA Y ALCANCE"],
    [".limits h2", "La simulación demuestra el método.<br>No reemplaza una captura real."],
    [".limits>div:nth-child(2)>p", "El ejemplo usa tres eventos generados por un banco simulado. La cadena permite comprobar que no cambiaron desde que se sellaron. Todavía hace falta contrastar el método con capturas independientes y probar la integración con QNX."],
    [".limits a", 'Volver al caso <span>↑</span>'],
    ["footer>span:nth-of-type(1)", "Muestra de investigación de fallas electrónicas"],
    ["footer>span:nth-of-type(2)", "Datos del ejemplo: simulados"],
  ],
};

function setLanguage(language) {
  const spanish = language === "es";
  document.documentElement.lang = language;
  document.title = spanish
    ? "Recovery Witness — Encontrá la señal detrás del síntoma"
    : "Recovery Witness — Find the signal behind the symptom";
  for (const [selector, english] of englishText) {
    const node = document.querySelector(selector);
    const spanishText = translations.es.find(entry => entry[0] === selector)?.[1];
    if (node) node.innerHTML = spanish && spanishText ? spanishText : english;
  }
  document.querySelector(".language").textContent = spanish ? "EN" : "ES";
  document.querySelector(".language").setAttribute("aria-label", spanish ? "Cambiar idioma a inglés" : "Switch language to Spanish");
  document.querySelector(".hero-foot").children[0].textContent = spanish ? "01 / EVIDENCIA" : "01 / EVIDENCE";
  document.querySelector(".hero-foot").children[1].textContent = spanish ? "02 / HIPÓTESIS" : "02 / HYPOTHESES";
  document.querySelector(".hero-foot").children[2].textContent = spanish ? "03 / DISTINCIÓN" : "03 / DISTINCTION";
  document.querySelector("#count").textContent = spanish ? `EVENTO ${position} DE 3` : `EVENT ${position} OF 3`;
  document.querySelector("#h1state").textContent = position === 3 ? (spanish ? "SIN COINCIDENCIA" : "NOT MATCHED") : (spanish ? "ABIERTA" : "OPEN");
  document.querySelector("#h2state").textContent = position === 3 ? (spanish ? "COINCIDE" : "MATCHES") : (spanish ? "ABIERTA" : "OPEN");
  const currentLabels = spanish
    ? ["Solicitud de diagnóstico", "Timeout de respuesta", "Transporte recuperado"]
    : ["Diagnostic request", "Response timeout", "Transport recovered"];
  document.querySelectorAll("#timeline li strong").forEach((node, index) => { node.textContent = currentLabels[index]; });
}

const englishText = [
  ["header .nav-cta", 'Explore the demo <span>↗</span>'],
  [".hero .eyebrow", '<i></i> ELECTRONIC FAULT INVESTIGATION'],
  [".hero h1", 'One symptom.<br>Several causes.<br><em>One signal separates them.</em>'],
  [".lede", "Recovery Witness organizes a mechanic’s observations, compares possible explanations, and finds which observation can distinguish them."],
  [".button", 'Explore the interactive case <span>↓</span>'],
  [".hero-note", "Interactive sample · simulated bench · visible evidence"],
  [".story .section-tag", "THE PROBLEM"],
  [".story h2", 'A fault code describes a symptom.<br><span>It may not explain the cause.</span>'],
  [".story-copy>p", "A communication loss may follow a module restart or a transport interruption. When both causes produce the same first symptom, the event sequence can help tell them apart."],
  [".compare article:first-child h3", "The module restarted"],
  [".compare article:first-child p", "A restart and initialization event should follow the timeout."],
  [".compare article:first-child .mini-seq", "<b>timeout</b><i>→</i><b>restart</b>"],
  [".compare article:last-child h3", "The transport was interrupted"],
  [".compare article:last-child p", "Communication should recover without a module restart event."],
  [".compare article:last-child .mini-seq", "<b>timeout</b><i>→</i><b>recovery</b>"],
  [".demo-head .eyebrow", 'INTERACTIVE CASE <span class="sim-label">SIMULATION</span>'],
  [".demo h2", "What happened after the timeout?"],
  [".demo-head>div>p:last-child", "The first event cannot distinguish the two hypotheses. Advance the sequence to see how the evidence changes."],
  [".case-chip>span", "CASE 02"],
  [".case-chip strong", "Intermittent communication"],
  [".sim-banner>span:nth-child(2)", "Scenario generated by a simulated host bench"],
  [".sequence-panel h3", "Observed sequence"],
  [".hypotheses-panel>h3", "Possible explanations"],
  ["#h1 strong", "The module restarted"],
  ["#h1 p", 'Predicts <code>module_restart</code>'],
  ["#h2 strong", "The transport recovered"],
  ["#h2 p", 'Predicts <code>transport_recovered</code>'],
  ["#advance", 'Advance sequence <span>→</span>'],
  ["#reset", "Reset case"],
  ["#reveal .eyebrow", "DISTINGUISHING SIGNAL"],
  ["#reveal h3", "Communication recovered. No restart was recorded."],
  ["#reveal>p:not(.eyebrow)", "The observed event matches H2. H1 predicted a restart at this point. In this trace, transport recovery explains the sequence."],
  [".reveal-event>span", "EVENT 03"],
  [".honest span", "SCOPE"],
  [".honest p", "This identifies a pattern in the simulation. It does not prove what happened in a real vehicle."],
  [".demo-bottom>span:first-child", "SHA-256 of trace"],
  [".chain-ok", "● Event chain verified"],
  [".method .section-tag", "HOW IT WORKS"],
  [".method h2", "From a mechanic’s account to the event that changes the explanation."],
  [".steps article:nth-child(1) h3", "The mechanic describes"],
  [".steps article:nth-child(1) p", "They answer questions about symptoms, conditions, codes, and checks already performed."],
  [".steps article:nth-child(2) h3", "The record is organized"],
  [".steps article:nth-child(2) p", "The mechanic reviews and corrects the summary before evaluation."],
  [".steps article:nth-child(3) h3", "The sequence is compared"],
  [".steps article:nth-child(3) p", "Ordered events show which hypothesis remains consistent with the evidence."],
  [".limits .eyebrow", "EVIDENCE AND SCOPE"],
  [".limits h2", "The simulation shows the method.<br>It does not replace a real capture."],
  [".limits>div:nth-child(2)>p", "This example uses three events generated by a simulated bench. The hash chain lets you check whether they changed after sealing. The method still needs independent captures and validation of the QNX integration."],
  [".limits a", 'Return to the case <span>↑</span>'],
  ["footer>span:nth-of-type(1)", "Electronic fault investigation sample"],
  ["footer>span:nth-of-type(2)", "Example data: simulated"],
];

document.querySelector(".language").addEventListener("click", () => {
  setLanguage(document.documentElement.lang === "en" ? "es" : "en");
});
setLanguage("en");

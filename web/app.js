"use strict";

const byId = id => document.getElementById(id);
const setText = (id, value) => { byId(id).textContent = value; };
const scenarioNames = {
  power_drop: "Caída de alimentación del módulo",
  message_loss: "Pérdida de mensajes de transporte",
  recovery_incomplete: "Recuperación incompleta",
  nominal_exchange: "Intercambio normal",
  partial_capture: "Captura parcial",
  divergent_trace: "Traza divergente",
};
const judgeQuestions = [
  {question: "¿Puede un mecánico cargar un caso respondiendo preguntas?", action: "Probar datos del taller"},
  {question: "¿Cómo se ve un intercambio normal?", scenario: "nominal_exchange"},
  {question: "¿Qué eventos muestran que el módulo reinició?", scenario: "power_drop"},
  {question: "¿Puede volver la comunicación sin un reinicio registrado?", scenario: "message_loss", action: "Probar caso 2", intake: true},
  {question: "¿Puede empezar la recuperación mientras el módulo sigue sin estar listo?", scenario: "recovery_incomplete"},
  {question: "¿Qué podemos decir si la grabación termina por timeout?", scenario: "partial_capture"},
  {question: "¿Qué pasa si la traza no coincide con ninguna firma?", scenario: "divergent_trace"},
];
let currentFile = null;
let busy = false;
let originalAnswers = null;
let aiAvailable = false;
let followupDefinitions = [];
let followupRoundLimit = 8;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function readableName(value) {
  return value.replaceAll("_", " ").replace(/^./, first => first.toUpperCase());
}

function status(message, error = false) {
  setText("status", message);
  byId("status").classList.toggle("error", error);
}

function setBusy(value) {
  busy = value;
  for (const id of ["file", "scenario", "demo", "followup-clue"]) byId(id).disabled = value;
  byId("followup-submit").disabled = value || !byId("followup-clue").value;
  byId("intake-fields").disabled = value;
  for (const button of byId("judge-prompts").querySelectorAll("button")) button.disabled = value;
  byId("pdf").disabled = value || !currentFile;
  byId("download-case").disabled = value || !currentFile;
}

async function request(path, body) {
  const options = {
    signal: AbortSignal.timeout(15000),
    ...(body && {method: "POST", headers: {"Content-Type": "application/json"}, body}),
  };
  const response = await fetch(path, options);
  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error);
  }
  return response;
}

function renderRecord(record, observations) {
  const list = byId("observations");
  list.replaceChildren(...observations.map(item => element("li", item.text)));
  list.hidden = observations.length === 0;
  const fields = byId("record");
  fields.replaceChildren();
  if (!record && !observations.length) fields.append(element("p", "No hay observaciones del mecánico."));
  if (!record) return;
  const details = element("dl", undefined, "record");
  function add(label, value, format = "dd") {
    const definition = element("dd");
    if (format === "pre") definition.append(element("pre", value));
    else definition.textContent = value;
    details.append(element("dt", label), definition);
  }
  add("Códigos reportados", record.dtcs.join(", ") || "Ninguno");
  if (record.scanner_report) add("Informe del escáner", record.scanner_report);
  if (record.freeze_frame) add("Instantánea", record.freeze_frame, "pre");
  for (const item of record.measurements) add(item.name, [item.value, item.unit].filter(Boolean).join(" "));
  for (const item of record.history) add("Historial", item);
  fields.append(details);
}

function benchResult(assessment, verification) {
  if (verification.bench_event_count === 0) return "Sin traza";
  if (!verification.valid || !assessment) return "No disponible";
  const results = {
    H0: "Intercambio normal", H1: "Módulo reiniciado", H2: "Transporte recuperado",
    H3: "Módulo todavía no listo",
  };
  if (Object.hasOwn(results, assessment.matched_hypothesis)) {
    return results[assessment.matched_hypothesis];
  }
  if (assessment.candidate_prefixes?.length) return "Traza incompleta";
  if (Array.isArray(assessment.candidate_prefixes)) return "Fuera del catálogo";
  return "Sin resolver";
}

function renderFinding(assessment, events, match, result) {
  byId("finding").hidden = true;
  if (!match || !Array.isArray(assessment.steps)) return null;

  for (const step of assessment.steps) {
    if (!step || !Array.isArray(step.remaining) || step.remaining.length !== 1 ||
        step.remaining[0] !== match || !Number.isInteger(step.sequence)) continue;
    const observed = events[step.sequence - 1];
    const expected = step.expected_by_hypothesis;
    if (!observed || !expected || observed.event_type !== step.observed_event ||
        expected[match] !== observed.event_type) continue;
    const alternatives = Object.entries(expected).filter(([id, prediction]) =>
      id !== match && typeof prediction === "string" && prediction !== observed.event_type);
    if (!alternatives.length) continue;

    const preceding = events[step.sequence - 2];
    const recoveredWithoutRestart = observed.event_type === "transport_recovered" &&
      events.every(event => event.event_type !== "module_restart");
    setText("finding-title", recoveredWithoutRestart ? "La comunicación volvió sin un reinicio registrado" : result);
    setText("finding-context", preceding
      ? `After “${readableName(preceding.event_type)}”, ${[match, ...alternatives.map(([id]) => id)].join(" and ")} were still possible. The next event separated their predictions.`
      : "El evento observado separó las predicciones registradas.");
    setText("finding-step", `Observado en el evento ${step.sequence} · respalda ${match}`);
    setText("finding-observed", readableName(observed.event_type));
    byId("finding-alternatives").replaceChildren(...alternatives.map(([id, prediction]) =>
      element("li", `${id} · ${readableName(prediction)}`)));
    byId("finding").hidden = false;
    return step.sequence;
  }
  return null;
}

function render({payload, sha256, verification, derived_bench_assessment: derivedBenchAssessment,
  bench_assessment_matches_events: assessmentMatchesEvents,
  hypothesis_catalogue_matches: hypothesisCatalogueMatches}, source) {
  const events = payload.observations.filter(item => item.source === "bench");
  const assessment = derivedBenchAssessment;
  const match = verification.valid ? assessment?.matched_hypothesis : null;

  setText("source", source);
  setText("case-id", payload.case_id);
  setText("integrity-badge", verification.valid ? "Integridad verificada" : "Advertencia de evidencia");
  byId("integrity-badge").classList.toggle("warn", !verification.valid);
  setText("seal", verification.case_seal_ok ? "Verificado" : "Falló");
  setText("chain", verification.event_linkage_ok && verification.event_integrity_ok ? "Verificada" : "No disponible");
  setText("event-count", verification.bench_event_count);
  const result = benchResult(assessment, verification);
  setText("lab-result", result);
  const pivotalSequence = renderFinding(assessment, events, match, result);
  setText("digest", sha256);
  byId("issues").replaceChildren(...verification.issues.map(issue => element("li", issue)));
  byId("issues").hidden = verification.issues.length === 0;

  setText("decision", payload.decision);
  setText("scope", payload.decision_scope);
  setText("next", payload.next_observation);
  setText("assessment", hypothesisCatalogueMatches === false
    ? "Las descripciones de hipótesis de este caso difieren del catálogo de referencia."
    : assessment?.scope || "Predicciones registradas en el caso");
  const probe = assessment?.next_bench_probe;
  const probeStatus = byId("bench-plan-status");
  const probeRequest = byId("bench-plan-request");
  const predictions = byId("bench-plan-predictions");
  const mismatch = assessmentMatchesEvents === false
    ? "La evaluación guardada era distinta; se muestra el resultado recalculado. " : "";
  const catalogueWarning = hypothesisCatalogueMatches === false
    ? "Las descripciones guardadas difieren del catálogo de referencia. " : "";
  const warningPrefix = `${catalogueWarning}${mismatch}`;
  const integrity = verification.valid ? ""
    : "La cadena de eventos no está disponible; esto se recalculó solo con los datos registrados. ";
  predictions.replaceChildren();
  if (!assessment) {
    setText("bench-plan-status", `${warningPrefix}No se puede recalcular esta evaluación con los campos públicos disponibles.`);
    probeRequest.hidden = true;
  } else if (!verification.case_seal_ok || !verification.case_schema_ok) {
    setText("bench-plan-status", "No disponible porque el sello o el esquema del caso no pasó la verificación.");
    probeRequest.hidden = true;
  } else if (verification.bench_event_count === 0) {
    setText("bench-plan-status", `${warningPrefix}Este caso no tiene una traza del host registrada.` +
      (probe ? ` El próximo evento diferenciador es la secuencia simulada ${probe.sequence}.` : ""));
    setText("bench-plan-request", `${assessment.requested_experiment} ${assessment.reason}`);
    probeRequest.hidden = false;
    if (probe) {
      const hypothesesById = new Map(payload.hypotheses.map(item => [item.id, item]));
      predictions.replaceChildren(...Object.entries(probe.predictions).map(([id, eventType]) => {
        const hypothesis = hypothesesById.get(id);
        const description = hypothesis && hypothesisCatalogueMatches !== false
          ? `${id} (${readableName(hypothesis.mechanism)})` : id;
        return element("li", `${description}: ${readableName(eventType)}`);
      }));
    }
  } else if (!verification.valid) {
    setText("bench-plan-status", `${warningPrefix}${integrity}La integridad de los eventos del host no pasó la verificación.`);
    probeRequest.hidden = true;
  } else if (probe) {
    setText("bench-plan-status", `${warningPrefix}${integrity}El próximo evento diferenciador es la secuencia simulada ${probe.sequence}.`);
    setText("bench-plan-request", `${assessment.requested_experiment} ${assessment.reason}`);
    probeRequest.hidden = false;
    const hypothesesById = new Map(payload.hypotheses.map(item => [item.id, item]));
    predictions.replaceChildren(...Object.entries(probe.predictions).map(([id, eventType]) => {
      const hypothesis = hypothesesById.get(id);
      const description = hypothesis && hypothesisCatalogueMatches !== false
        ? `${id} (${readableName(hypothesis.mechanism)})` : id;
      return element("li", `${description}: ${readableName(eventType)}`);
    }));
  } else if (assessment.matched_hypothesis) {
    setText("bench-plan-status", `${warningPrefix}La firma simulada completa coincide con ${assessment.matched_hypothesis}; no se pidió otro evento.`);
    probeRequest.hidden = true;
  } else if (assessment.candidate_prefixes.length === 0) {
    setText("bench-plan-status", `${warningPrefix}La traza no coincide con las firmas de referencia; no se seleccionó otra prueba.`);
    probeRequest.hidden = true;
  } else {
    setText("bench-plan-status", `${warningPrefix}La evaluación recalculada no tiene otro evento diferenciador para este prefijo.`);
    setText("bench-plan-request", `${assessment.requested_experiment} ${assessment.reason}`);
    probeRequest.hidden = false;
  }
  probeStatus.classList.toggle("warn", !verification.valid || assessmentMatchesEvents === false ||
    hypothesisCatalogueMatches === false || !assessment);
  const compatible = new Set(payload.model_compatible_hypotheses || payload.hypotheses.map(item => item.id));
  byId("hypotheses").replaceChildren(...payload.hypotheses.map(item => {
    const matched = match && item.id === match;
    const retained = compatible.has(item.id);
    const card = element("li", undefined, matched ? "matched" : retained ? "compatible" : "not-compatible");
    const labels = element("div", undefined, "hypothesis-label");
    if (item.id) labels.append(element("span", item.id, "hypothesis-id"));
    if (matched) labels.append(element("span", "Matched simulated trace", "match-label"));
    if (Array.isArray(payload.model_compatible_hypotheses)) {
      labels.append(element("span", retained ? "Compatible with clue in this catalogue" :
        "Not compatible with clue in this catalogue",
                            "match-label"));
    }
    card.append(labels, element("h4", readableName(item.mechanism)), element("p", item.prediction));
    return card;
  }));
  byId("events").replaceChildren(...events.map(event => {
    const row = element("li", undefined, event.sequence === pivotalSequence ? "pivotal" : "");
    const copy = element("div");
    const detail = element("details");
    detail.append(element("summary", "Detalles del evento"), element("code", event.event_type));
    if (event.event_hash) detail.append(element("code", event.event_hash));
    copy.append(element("strong", readableName(event.event_type)), detail);
    row.append(element("span", String(event.sequence).padStart(2, "0"), "event-index"), copy);
    return row;
  }));
  byId("no-events").hidden = events.length > 0;
  renderRecord(payload.mechanic_record, payload.observations.filter(item => item.source === "mechanic"));
  const followups = payload.reported_followups || [];
  const history = byId("followup-history");
  history.replaceChildren(...followups.map(item =>
    element("li", `Round ${item.round_number}: ${item.reported_text}`)));
  const canFollowUp = verification.readable && verification.case_seal_ok &&
    followups.length < followupRoundLimit;
  byId("followup").hidden = !canFollowUp && followups.length === 0;
  byId("followup-submit").hidden = !canFollowUp;
  byId("followup-clue").value = "";
  byId("followup-submit").disabled = true;
  setText("followup-status", followups.length >= followupRoundLimit
    ? "Se alcanzó el límite de rondas de seguimiento."
    : followups.length ? "Los seguimientos anteriores del mecánico se conservan abajo."
      : "La actualización de compatibilidad se limita al catálogo de referencia.");
  byId("empty").hidden = true;
  byId("case").hidden = false;
  byId("case-id").focus();
}

async function openCase(getFile, source, trigger) {
  if (busy) return;
  setBusy(true);
  let opened = false;
  status("Comprobando la integridad del caso…");
  try {
    const file = await getFile();
    if (file.size > 1024 * 1024) throw new Error("Elegí un archivo de caso de 1 MiB o menos.");
    const response = await request("/api/review", file);
    const view = await response.json();
    render(view, source);
    currentFile = file;
    opened = true;
    status(view.verification.valid ? "Caso abierto." : "Caso abierto con limitaciones de evidencia.");
  } catch (error) {
    const message = error.name === "TimeoutError" ? "La revisión del caso agotó el tiempo." : error.message;
    status(currentFile ? message + " El caso anterior sigue abierto." : message, true);
  } finally {
    setBusy(false);
    if (!opened) trigger.focus();
  }
}

byId("file").addEventListener("change", event => {
  const file = event.target.files[0];
  if (file) openCase(() => file, "IMPORTED CASE", event.target);
  event.target.value = "";
});

byId("demo").addEventListener("click", () => {
  const name = byId("scenario").value;
  openDemo(name, byId("demo"));
});

byId("pdf").addEventListener("click", async () => {
  if (busy || !currentFile) return;
  setBusy(true);
  status("Preparando el PDF…");
  try {
    const response = await request("/api/pdf", currentFile);
    saveFile(await response.blob(), "case-report.pdf");
    status("PDF generado.");
  } catch (error) {
    status(error.name === "TimeoutError" ? "La generación del PDF agotó el tiempo." : error.message, true);
  } finally {
    setBusy(false);
    byId("pdf").focus();
  }
});

function saveFile(blob, name) {
  const url = URL.createObjectURL(blob);
  const link = element("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

byId("download-case").addEventListener("click", () => {
  if (currentFile) saveFile(currentFile, "sealed-case.json");
});

byId("followup-clue").addEventListener("change", () => {
  byId("followup-submit").disabled = !byId("followup-clue").value || busy;
});

byId("followup-submit").addEventListener("click", async () => {
  if (busy || !currentFile || !byId("followup-clue").value) return;
  setBusy(true);
  setText("followup-status", "Sellando el seguimiento reportado por el mecánico…");
  try {
    const parent = JSON.parse(await currentFile.text());
    const response = await request("/api/followup", JSON.stringify({
      parent, clue_code: byId("followup-clue").value,
    }));
    const file = await response.blob();
    const view = await (await request("/api/review", file)).json();
    render(view, "MECHANIC FOLLOW-UP · REPORTED OBSERVATION");
    currentFile = file;
    status(view.verification.valid ? "Seguimiento sellado y caso actualizado." :
      "Seguimiento sellado con limitaciones de evidencia.");
  } catch (error) {
    setText("followup-status", error.name === "TimeoutError"
      ? "El seguimiento agotó el tiempo. El caso anterior sigue abierto."
      : error.message);
  } finally {
    setBusy(false);
  }
});

function intakeStatus(message, error = false) {
  setText("intake-status", message);
  byId("intake-status").classList.toggle("error", error);
}

function fillIntake(values) {
  const form = byId("intake-form");
  for (const [key, value] of Object.entries(values)) {
    form.elements.namedItem(key).value = value;
  }
}

function intakeStage(mode) {
  const review = mode !== null;
  setText("intake-step", review ? "2 / 2 · REGISTRO DEL MECÁNICO" : "1 / 2 · DATOS DEL TALLER");
  setText("intake-title", review ? "Revisá el registro del mecánico" : "¿Qué observaste?");
  setText("intake-help", review
    ? "Compará el borrador con lo que observaste. Editá cualquier detalle antes de confirmar."
    : "Describí lo que viste. Dejá en blanco lo que no sepas.");
  setText("intake-primary", review ? "Confirmar y evaluar" : "Preparar borrador local");
  byId("intake-confirm").hidden = !review;
  byId("intake-back").hidden = !review;
  byId("intake-sample").hidden = review;
  byId("intake-ai").hidden = review || !aiAvailable;
  intakeStatus(review ? (mode === "openai" ? "Borrador de OpenAI listo para revisar." : "Borrador local listo para revisar.") : "");
  byId("intake-title").focus();
}

byId("intake-back").addEventListener("click", () => {
  fillIntake(originalAnswers);
  originalAnswers = null;
  intakeStage(null);
});

function loadSampleAnswers(scenario = "") {
  byId("intake-title").focus();
  if (originalAnswers !== null) {
    intakeStatus("Terminá de revisar el borrador actual antes de cargar un preset.", true);
    return;
  }
  const form = byId("intake-form");
  if ([...new FormData(form).values()].some(value => value.trim())) {
    intakeStatus("Las respuestas de ejemplo están disponibles cuando el cuestionario está vacío.", true);
    return;
  }
  fillIntake({
    symptom: "El escáner perdió brevemente la comunicación con el módulo de control.",
    conditions: "Contacto puesto durante un escaneo de diagnóstico.",
    dtcs: "U0100",
    scanner: scenario === "message_loss"
      ? "La primera solicitud agotó el tiempo. No pude saber si el módulo se reinició."
      : "El módulo volvió a responder después de la segunda solicitud.",
  });
  if (scenario) byId("intake-scenario").value = scenario;
  intakeStatus(scenario
    ? "Se cargaron las respuestas del caso 2. Prepará el borrador y confirmalo para ver qué revela la traza."
    : "Se cargaron respuestas de práctica. Editalas o prepará un borrador.");
}

byId("intake-sample").addEventListener("click", () => loadSampleAnswers());

byId("intake-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (busy) return;
  const fields = Object.fromEntries(new FormData(event.target));
  const reviewing = originalAnswers !== null;
  const mode = event.submitter?.id === "intake-ai" ? "openai" : "local";
  const body = reviewing
    ? {confirmed: fields, scenario: byId("intake-scenario").value}
    : {answers: fields, mode};
  setBusy(true);
  intakeStatus(reviewing ? "Evaluando el registro confirmado…" : "Preparando tu borrador…");
  try {
    const response = await request(reviewing ? "/api/evaluate" : "/api/draft", JSON.stringify(body));
    if (reviewing) {
      const file = await response.blob();
      const view = await (await request("/api/review", file)).json();
      render(view, body.scenario ? "DATOS DEL TALLER · HOST SIMULADO" : "DATOS DEL TALLER");
      currentFile = file;
      intakeStatus("Evaluación completa. Podés guardar el caso sellado o descargar su PDF.");
      status(view.verification.valid ? "Caso abierto." : "Caso abierto con limitaciones de evidencia.");
    } else {
      const {draft} = await response.json();
      fillIntake(draft);
      originalAnswers = fields;
      intakeStage(mode);
    }
  } catch (error) {
    intakeStatus(error.name === "TimeoutError" ? "Este paso agotó el tiempo. Podés reintentarlo." : error.message, true);
  } finally {
    setBusy(false);
  }
});

function openDemo(name, trigger) {
  openCase(async () => (await request("/api/demo/" + encodeURIComponent(name))).blob(),
           "SIMULATED HOST DEMO", trigger);
}

function showJudgeQuestions(demos) {
  const list = byId("judge-prompts");
  list.replaceChildren();
  for (const {question, scenario, action, intake} of judgeQuestions) {
    if (scenario && !demos.includes(scenario)) continue;
    const row = element("li");
    const button = element("button", action || "Abrir " + scenarioNames[scenario].toLowerCase());
    button.type = "button";
    button.disabled = busy;
    button.addEventListener("click", () => {
      if (intake) loadSampleAnswers(scenario);
      else if (scenario) openDemo(scenario, button);
      else byId("intake-title").focus();
    });
    row.append(element("span", question), button);
    list.append(row);
  }
}

async function discoverDemos() {
  try {
    const {openai, scenarios: demos, followups, followup_round_limit: roundLimit} =
      await (await request("/api/intake-options")).json();
    showJudgeQuestions(demos);
    aiAvailable = openai;
    followupDefinitions = followups;
    followupRoundLimit = roundLimit;
    const emptyFollowup = element("option", "Elegir una pista");
    emptyFollowup.value = "";
    byId("followup-clue").replaceChildren(
      emptyFollowup,
      ...followupDefinitions.map(item => {
        const option = element("option", item.label);
        option.value = item.code;
        return option;
      }));
    byId("intake-ai").hidden = !openai || originalAnswers !== null;
    if (!demos.length) return;
    for (const name of demos) {
      const option = element("option", scenarioNames[name]);
      option.value = name;
      byId("scenario").append(option);
      const evaluationOption = option.cloneNode(true);
      evaluationOption.textContent = "Simulado: " + option.textContent;
      byId("intake-scenario").append(evaluationOption);
    }
    byId("demos").hidden = false;
    if (!busy && !currentFile && !byId("status").textContent) {
      status(`Hay ${demos.length} escenarios simulados del host disponibles.`);
    }
  } catch {
    if (!busy && !currentFile) status("Los escenarios del host no están disponibles. Igual podés abrir un caso JSON.");
  }
}

showJudgeQuestions([]);
discoverDemos();

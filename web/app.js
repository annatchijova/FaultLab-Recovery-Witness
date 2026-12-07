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
  setText("integrity-badge", verification.valid ? "Integrity checks passed" : "Evidence warning");
  byId("integrity-badge").classList.toggle("warn", !verification.valid);
  setText("seal", verification.case_seal_ok ? "Verified" : "Failed");
  setText("chain", verification.event_linkage_ok && verification.event_integrity_ok ? "Verified" : "Unavailable");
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
    ? "Hypothesis descriptions in this case differ from the fixed reference catalogue."
    : assessment?.scope || "Predictions recorded in the case");
  const probe = assessment?.next_bench_probe;
  const probeStatus = byId("bench-plan-status");
  const probeRequest = byId("bench-plan-request");
  const predictions = byId("bench-plan-predictions");
  const mismatch = assessmentMatchesEvents === false
    ? "The stored assessment differed; showing the recomputed result. " : "";
  const catalogueWarning = hypothesisCatalogueMatches === false
    ? "Stored hypothesis descriptions differ from the fixed reference catalogue. " : "";
  const warningPrefix = `${catalogueWarning}${mismatch}`;
  const integrity = verification.valid ? ""
    : "The event chain is unavailable; this is recomputed from recorded data only. ";
  predictions.replaceChildren();
  if (!assessment) {
    setText("bench-plan-status", `${warningPrefix}This assessment cannot be recomputed from the available public event fields.`);
    probeRequest.hidden = true;
  } else if (!verification.case_seal_ok || !verification.case_schema_ok) {
    setText("bench-plan-status", "Unavailable because the case seal or schema did not pass verification.");
    probeRequest.hidden = true;
  } else if (verification.bench_event_count === 0) {
    setText("bench-plan-status", `${warningPrefix}No host trace is recorded for this case.` +
      (probe ? ` The next distinguishing event is simulated sequence ${probe.sequence}.` : ""));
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
    setText("bench-plan-status", `${warningPrefix}${integrity}The host event integrity checks did not pass.`);
    probeRequest.hidden = true;
  } else if (probe) {
    setText("bench-plan-status", `${warningPrefix}${integrity}The next discriminating event is simulated sequence ${probe.sequence}.`);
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
    setText("bench-plan-status", `${warningPrefix}The recomputed complete simulated signature matches ${assessment.matched_hypothesis}; no further event was requested.`);
    probeRequest.hidden = true;
  } else if (assessment.candidate_prefixes.length === 0) {
    setText("bench-plan-status", `${warningPrefix}The recorded trace fits none of the current reference signatures; this assessment selected no next probe.`);
    probeRequest.hidden = true;
  } else {
    setText("bench-plan-status", `${warningPrefix}The recomputed assessment has no additional discriminating event at this capture prefix.`);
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
    detail.append(element("summary", "Event details"), element("code", event.event_type));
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
    ? "The follow-up round limit has been reached."
    : followups.length ? "Previous mechanic-reported follow-ups are preserved below."
      : "The compatibility update is limited to the fixed reference catalogue.");
  byId("empty").hidden = true;
  byId("case").hidden = false;
  byId("case-id").focus();
}

async function openCase(getFile, source, trigger) {
  if (busy) return;
  setBusy(true);
  let opened = false;
  status("Checking case integrity…");
  try {
    const file = await getFile();
    if (file.size > 1024 * 1024) throw new Error("Select a case file of 1 MiB or smaller.");
    const response = await request("/api/review", file);
    const view = await response.json();
    render(view, source);
    currentFile = file;
    opened = true;
    status(view.verification.valid ? "Case opened." : "Case opened with evidence limitations.");
  } catch (error) {
    const message = error.name === "TimeoutError" ? "The case review timed out." : error.message;
    status(currentFile ? message + " The previous case is still open." : message, true);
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
  status("Preparing the PDF…");
  try {
    const response = await request("/api/pdf", currentFile);
    saveFile(await response.blob(), "case-report.pdf");
    status("PDF generated.");
  } catch (error) {
    status(error.name === "TimeoutError" ? "PDF generation timed out." : error.message, true);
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
  setText("followup-status", "Sealing the mechanic-reported follow-up…");
  try {
    const parent = JSON.parse(await currentFile.text());
    const response = await request("/api/followup", JSON.stringify({
      parent, clue_code: byId("followup-clue").value,
    }));
    const file = await response.blob();
    const view = await (await request("/api/review", file)).json();
    render(view, "MECHANIC FOLLOW-UP · REPORTED OBSERVATION");
    currentFile = file;
    status(view.verification.valid ? "Follow-up sealed and case updated." :
      "Follow-up sealed with evidence limitations.");
  } catch (error) {
    setText("followup-status", error.name === "TimeoutError"
      ? "The follow-up timed out. The previous case remains open."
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
  setText("intake-step", review ? "2 / 2 · MECHANIC RECORD" : "1 / 2 · WORKSHOP INTAKE");
  setText("intake-title", review ? "Review the mechanic record" : "What did you observe?");
  setText("intake-help", review
    ? "Check the draft against what you observed. Edit any detail before confirming."
    : "Describe what you saw. Leave unknown details blank.");
  setText("intake-primary", review ? "Confirm and evaluate" : "Prepare local draft");
  byId("intake-confirm").hidden = !review;
  byId("intake-back").hidden = !review;
  byId("intake-sample").hidden = review;
  byId("intake-ai").hidden = review || !aiAvailable;
  intakeStatus(review ? (mode === "openai" ? "OpenAI draft ready for review." : "Local draft ready for review.") : "");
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
    intakeStatus("Finish reviewing the current draft before loading a preset.", true);
    return;
  }
  const form = byId("intake-form");
  if ([...new FormData(form).values()].some(value => value.trim())) {
    intakeStatus("Sample answers are available when the questionnaire is empty.", true);
    return;
  }
  fillIntake({
    symptom: "The scan tool briefly lost communication with the control module.",
    conditions: "Ignition on during a diagnostic scan.",
    dtcs: "U0100",
    scanner: scenario === "message_loss"
      ? "The first request timed out. I could not tell whether the module had reset."
      : "The module responded again after a second request.",
  });
  if (scenario) byId("intake-scenario").value = scenario;
  intakeStatus(scenario
    ? "Case 2 answers loaded. Prepare the draft and confirm to see what the trace reveals."
    : "Training answers loaded. Edit them or prepare a draft.");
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
  intakeStatus(reviewing ? "Evaluating the confirmed record…" : "Preparing your draft…");
  try {
    const response = await request(reviewing ? "/api/evaluate" : "/api/draft", JSON.stringify(body));
    if (reviewing) {
      const file = await response.blob();
      const view = await (await request("/api/review", file)).json();
      render(view, body.scenario ? "WORKSHOP INTAKE · SIMULATED HOST" : "WORKSHOP INTAKE");
      currentFile = file;
      intakeStatus("Evaluation complete. You can save the sealed case or download its PDF.");
      status(view.verification.valid ? "Case opened." : "Case opened with evidence limitations.");
    } else {
      const {draft} = await response.json();
      fillIntake(draft);
      originalAnswers = fields;
      intakeStage(mode);
    }
  } catch (error) {
    intakeStatus(error.name === "TimeoutError" ? "This step timed out. You can retry." : error.message, true);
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
    const button = element("button", action || "Open " + scenarioNames[scenario].toLowerCase());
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
    const emptyFollowup = element("option", "Choose a clue");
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
      evaluationOption.textContent = "Simulated: " + option.textContent;
      byId("intake-scenario").append(evaluationOption);
    }
    byId("demos").hidden = false;
    if (!busy && !currentFile && !byId("status").textContent) {
      status(`${demos.length} simulated host scenarios available.`);
    }
  } catch {
    if (!busy && !currentFile) status("Host demos are unavailable. You can still open a case JSON file.");
  }
}

showJudgeQuestions([]);
discoverDemos();

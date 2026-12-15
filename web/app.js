"use strict";

const byId = id => document.getElementById(id);
const setText = (id, value) => { byId(id).textContent = value; };
const setValue = (id, value) => { byId(id).value = value; };

const STRINGS = {
  en: {
    skip_link: "Go to the case workspace",
    badge_local: "LOCAL WORKSPACE",
    badge_public: "PUBLIC READ-ONLY DEMO",
    eyebrow_evidence: "ECU DIAGNOSTIC EVIDENCE",
    workspace_title: "Case workspace",
    public_title: "The module stopped responding. Did it restart?",
    public_intro: "Compare two simulated faults after the same timeout. Open a recorded host case to see what separates them.",
    open_message_loss: "Open the message-loss case",
    workspace_intro: "Tell us what you observed, review the record, and choose the next check. The simulation helps separate hypotheses; it does not diagnose the vehicle.",
    judge_guide_summary: "Questions for the demo",
    judge_guide_help: "Pick a question to see the evidence behind each answer.",
    case_studies_title: "Two additional workshop cases",
    case_studies_help: "Open the sealed JSON automatically. The full explanation remains available in the linked Markdown case.",
    case_study_open: "Open case",
    resources_title: "Project resources",
    resources_help: "Explore the source, presentation PDF, and the JSON files used by the two workshop cases.",
    resource_github: "GitHub repository",
    resource_pdf: "Download the QNX Global Hackathon PDF",
    resource_case_1_json: "Copy Case 1 JSON",
    resource_case_1_md: "read its Markdown explanation",
    resource_case_2_json: "Copy Case 2 JSON",
    resource_case_2_md: "read its Markdown explanation",
    intake_step_1: "1 / 2 · WORKSHOP DATA",
    intake_step_2: "2 / 2 · MECHANIC RECORD",
    intake_title_initial: "What did you observe?",
    intake_title_review: "Review the mechanic record",
    intake_help_initial: "Describe what you saw. Leave blank what you don't know.",
    intake_help_review: "Compare the draft with what you observed. Edit any detail before confirming.",
    intake_primary_initial: "Prepare local draft",
    intake_primary_review: "Confirm and evaluate",
    label_symptom: "What happened?",
    label_conditions: "When does it happen?",
    label_dtcs: "What fault codes did you read?",
    label_scanner: "What else did the scanner show?",
    details_snapshot_summary: "Scanner snapshot, measurements, and history",
    label_freeze_frame: "What did the scanner show when it saved the code?",
    placeholder_freeze_frame: "Engine speed, battery voltage, or other readings",
    label_measurement_name: "What did you measure?",
    label_measurement_value: "What value did it read?",
    label_measurement_unit: "Unit",
    label_history: "What checks or repairs have already been done?",
    label_evaluation_source: "Evaluation source",
    option_no_bench_trace: "No bench trace",
    btn_prepare_openai: "Prepare with OpenAI",
    btn_back_to_answers: "Back to answers",
    btn_use_sample_answers: "Use sample answers",
    btn_open_json_case: "Open JSON case",
    btn_open_demo_result: "Open sample result",
    btn_save_case: "Save case",
    btn_download_pdf: "Download PDF",
    empty_title: "Open a sealed case",
    empty_help: "Fill in the workshop data, open a sample result, or import an existing case.",
    finding_eyebrow: "SIMULATED TRACE FINDING",
    other_expected_signatures: "Other expected signatures",
    metric_bench_result: "Simulated bench result",
    metric_case_seal: "Case seal",
    metric_event_chain: "Event chain",
    metric_host_events: "Host events",
    host_events_heading: "Host event sequence",
    host_events_sub: "Order recorded in the simulation",
    no_host_events: "No host events recorded.",
    bench_plan_heading: "Recomputed simulated bench plan",
    bench_plan_disclaimer: "Predictions come from the case's public event sequence, not vehicle observations. The SHA-256 seal checks consistency; it does not authenticate who produced the case.",
    vehicle_tracking_heading: "Vehicle tracking",
    next_obs_heading: "Next observation for human review",
    vehicle_decision_label: "Vehicle decision",
    hypotheses_heading: "Competing hypotheses",
    followup_heading: "Record a mechanic follow-up",
    followup_help: "Choose a structured clue that appears in the record. If it's missing or unclear, choose «No discriminating record». Missing evidence does not rule out a mechanism.",
    label_followup_clue: "What did the record show?",
    option_choose_a_clue: "Choose a clue",
    followup_disclaimer: "This only changes compatibility with the reference catalogue. It does not diagnose the vehicle.",
    btn_submit_followup: "Record follow-up and update candidates",
    mechanic_evidence_heading: "Evidence reported by the mechanic",
    case_integrity_heading: "Case integrity",
    hashes_disclaimer: "The hashes check the integrity of the received data. Producer identity and capture provenance require independent evidence.",
    footer_tagline: "Local case review",

    scenario_power_drop: "Module power drop",
    scenario_message_loss: "Transport message loss",
    scenario_recovery_incomplete: "Incomplete recovery",
    scenario_nominal_exchange: "Nominal exchange",
    scenario_partial_capture: "Partial capture",
    scenario_divergent_trace: "Divergent trace",

    judge_q_intake: "Can a mechanic load a case by answering questions?",
    judge_a_intake: "Try workshop data",
    judge_q_nominal: "What does a normal exchange look like?",
    judge_q_power_drop: "What events show the module restarted?",
    judge_q_message_loss: "Can communication return without a recorded restart?",
    judge_a_message_loss: "Try case 2",
    judge_q_recovery_incomplete: "Can recovery start while the module is still not ready?",
    judge_q_partial_capture: "What can we say if the recording ends in a timeout?",
    judge_q_divergent_trace: "What happens if the trace matches no known signature?",
    open_prefix: "Open {name}",

    record_empty: "No mechanic observations.",
    record_dtcs_label: "Reported codes",
    record_none: "None",
    record_scanner_label: "Scanner report",
    record_freeze_frame_label: "Snapshot",
    record_history_label: "History",

    bench_no_trace: "No trace",
    bench_unavailable: "Not available",
    bench_h0: "Nominal exchange",
    bench_h1: "Module restarted",
    bench_h2: "Transport recovered",
    bench_h3: "Module still not ready",
    bench_incomplete: "Incomplete trace",
    bench_out_of_catalogue: "Outside the catalogue",
    bench_unresolved: "Unresolved",

    finding_recovered_no_restart: "Communication returned without a recorded restart",
    finding_context_template: "After “{event}”, {ids} were still possible. The next event separated their predictions.",
    finding_context_fallback: "The observed event separated the recorded predictions.",
    finding_step_template: "Observed at event {seq} · supports {match}",
    match_label: "Matched simulated trace",
    compatible_label: "Compatible with clue in this catalogue",
    incompatible_label: "Not compatible with clue in this catalogue",
    event_details_label: "Event details",

    integrity_verified: "Integrity verified",
    integrity_warning: "Evidence warning",
    seal_ok: "Verified",
    seal_failed: "Failed",
    chain_ok: "Verified",
    chain_unavailable: "Not available",
    hypotheses_mismatch: "This case's hypothesis descriptions differ from the reference catalogue.",
    scope_default: "Predictions recorded in the case",
    mismatch_prefix: "The saved assessment was different; the recomputed result is shown. ",
    catalogue_warning_prefix: "The saved descriptions differ from the reference catalogue. ",
    integrity_fallback_prefix: "The event chain is not available; this was recomputed from recorded data alone. ",
    bench_status_no_recompute: "This assessment cannot be recomputed with the public fields available.",
    bench_status_seal_invalid: "Not available because the case seal or schema did not pass verification.",
    bench_status_no_trace: "This case has no recorded host trace.",
    bench_status_no_trace_with_probe: " The next differentiating event is simulated sequence {seq}.",
    bench_status_integrity_failed: "Host event integrity did not pass verification.",
    bench_status_next_event: "The next differentiating event is simulated sequence {seq}.",
    bench_status_matched: "The complete simulated signature matches {match}; no further event was requested.",
    bench_status_no_signature_match: "The trace does not match any reference signature; no further test was selected.",
    bench_status_no_more_events: "The recomputed assessment has no further differentiating event for this prefix.",

    followup_round_template: "Round {n}: {text}",
    followup_limit_reached: "The follow-up round limit was reached.",
    followup_previous_preserved: "Previous mechanic follow-ups are preserved below.",
    followup_update_note: "The compatibility update is limited to the reference catalogue.",

    checking_integrity: "Checking case integrity…",
    file_too_large: "Choose a case file of 1 MiB or less.",
    review_timeout: "The case review timed out.",
    previous_case_still_open: " The previous case is still open.",
    case_opened: "Case opened.",
    case_opened_with_limitations: "Case opened with evidence limitations.",
    workshop_case_supported: "Supported workshop diagnosis",
    workshop_case_plan: "This sealed workshop case contains recorded measurements, inspection findings and repair validation; it is not a simulated host trace.",

    preparing_pdf: "Preparing the PDF…",
    pdf_generated: "PDF generated.",
    pdf_timeout: "PDF generation timed out.",

    sealing_followup: "Sealing the mechanic-reported follow-up…",
    followup_sealed: "Follow-up sealed and case updated.",
    followup_sealed_with_limitations: "Follow-up sealed with evidence limitations.",
    followup_timeout: "The follow-up timed out. The previous case is still open.",

    draft_ready_openai: "OpenAI draft ready for review.",
    draft_ready_local: "Local draft ready for review.",

    finish_review_before_preset: "Finish reviewing the current draft before loading a preset.",
    sample_answers_need_empty_form: "Sample answers are available when the questionnaire is empty.",
    sample_symptom: "The scanner briefly lost communication with the control module.",
    sample_conditions: "Ignition on during a diagnostic scan.",
    sample_scanner_message_loss: "The first request timed out. I couldn't tell if the module restarted.",
    sample_scanner_other: "The module responded again after the second request.",
    sample_loaded_case2: "Case 2 answers loaded. Prepare the draft and confirm it to see what the trace reveals.",
    sample_loaded_practice: "Practice answers loaded. Edit them or prepare a draft.",

    evaluating_record: "Evaluating the confirmed record…",
    preparing_draft: "Preparing your draft…",
    source_workshop_simulated: "WORKSHOP DATA · SIMULATED HOST",
    source_workshop: "WORKSHOP DATA",
    evaluation_complete: "Evaluation complete. You can save the sealed case or download its PDF.",
    step_timeout_retry: "This step timed out. You can try again.",

    source_simulated_demo: "SIMULATED HOST DEMO",
    source_imported_case: "IMPORTED CASE",
    source_followup: "MECHANIC FOLLOW-UP · REPORTED OBSERVATION",

    choose_a_clue: "Choose a clue",
    demos_available_template: "{n} simulated host scenarios are available.",
    demos_unavailable: "Host scenarios are not available. You can still open a JSON case.",
    simulated_prefix: "Simulated: {name}",
  },
  es: {
    skip_link: "Ir al espacio de trabajo",
    badge_local: "ESPACIO LOCAL",
    badge_public: "DEMO PÚBLICA DE SOLO LECTURA",
    eyebrow_evidence: "EVIDENCIA DE DIAGNÓSTICO ECU",
    workspace_title: "Espacio del caso",
    public_title: "El módulo dejó de responder. ¿Se reinició?",
    public_intro: "Compará dos fallas simuladas después de la misma espera agotada. Abrí un caso registrado en el host para ver qué las distingue.",
    open_message_loss: "Abrir el caso de pérdida de mensajes",
    workspace_intro: "Contá qué observaste, revisá el registro y elegí la próxima comprobación. La simulación ayuda a separar hipótesis; no diagnostica el vehículo.",
    judge_guide_summary: "Preguntas para la demo",
    judge_guide_help: "Elegí una pregunta para ver la evidencia detrás de cada respuesta.",
    case_studies_title: "Dos casos de taller adicionales",
    case_studies_help: "Abrí el JSON sellado automáticamente. La explicación completa queda disponible en el caso Markdown vinculado.",
    case_study_open: "Abrir caso",
    resources_title: "Recursos del proyecto",
    resources_help: "Explorá el código, el PDF de presentación y los JSON usados por los dos casos de taller.",
    resource_github: "Repositorio de GitHub",
    resource_pdf: "Descargar el PDF del QNX Global Hackathon",
    resource_case_1_json: "Copiar JSON del caso 1",
    resource_case_1_md: "leer su explicación Markdown",
    resource_case_2_json: "Copiar JSON del caso 2",
    resource_case_2_md: "leer su explicación Markdown",
    intake_step_1: "1 / 2 · DATOS DEL TALLER",
    intake_step_2: "2 / 2 · REGISTRO DEL MECÁNICO",
    intake_title_initial: "¿Qué observaste?",
    intake_title_review: "Revisá el registro del mecánico",
    intake_help_initial: "Describí lo que viste. Dejá en blanco lo que no sepas.",
    intake_help_review: "Compará el borrador con lo que observaste. Editá cualquier detalle antes de confirmar.",
    intake_primary_initial: "Preparar borrador local",
    intake_primary_review: "Confirmar y evaluar",
    label_symptom: "¿Qué pasó?",
    label_conditions: "¿Cuándo pasa?",
    label_dtcs: "¿Qué códigos de falla leíste?",
    label_scanner: "¿Qué más mostró el escáner?",
    details_snapshot_summary: "Instantánea del escáner, mediciones e historial",
    label_freeze_frame: "¿Qué mostraba el escáner cuando guardó el código?",
    placeholder_freeze_frame: "Engine speed, battery voltage, or other readings",
    label_measurement_name: "¿Qué mediste?",
    label_measurement_value: "¿Qué valor dio?",
    label_measurement_unit: "Unidad",
    label_history: "¿Qué revisiones o reparaciones ya se hicieron?",
    label_evaluation_source: "Fuente de evaluación",
    option_no_bench_trace: "Sin traza de banco",
    btn_prepare_openai: "Preparar con OpenAI",
    btn_back_to_answers: "Volver a las respuestas",
    btn_use_sample_answers: "Usar respuestas de ejemplo",
    btn_open_json_case: "Abrir caso JSON",
    btn_open_demo_result: "Abrir resultado de ejemplo",
    btn_save_case: "Guardar caso",
    btn_download_pdf: "Descargar PDF",
    empty_title: "Abrí un caso sellado",
    empty_help: "Completá los datos del taller, abrí un resultado de ejemplo o importá un caso existente.",
    finding_eyebrow: "HALLAZGO DE LA TRAZA SIMULADA",
    other_expected_signatures: "Otras firmas previstas",
    metric_bench_result: "Resultado del banco simulado",
    metric_case_seal: "Sello del caso",
    metric_event_chain: "Cadena de eventos",
    metric_host_events: "Eventos del host",
    host_events_heading: "Secuencia de eventos del host",
    host_events_sub: "Orden registrado en la simulación",
    no_host_events: "No hay eventos del host registrados.",
    bench_plan_heading: "Plan de banco simulado recalculado",
    bench_plan_disclaimer: "Las predicciones salen de la secuencia pública del caso, no de observaciones del vehículo. El sello SHA-256 comprueba consistencia; no autentica quién produjo el caso.",
    vehicle_tracking_heading: "Seguimiento del vehículo",
    next_obs_heading: "Próxima observación para revisión humana",
    vehicle_decision_label: "Decisión sobre el vehículo",
    hypotheses_heading: "Hipótesis en competencia",
    followup_heading: "Registrar un seguimiento del mecánico",
    followup_help: "Elegí una pista estructurada que figure en el registro. Si falta o no es clara, elegí «Sin registro discriminante». La falta de evidencia no descarta un mecanismo.",
    label_followup_clue: "¿Qué mostró el registro?",
    option_choose_a_clue: "Elegir una pista",
    followup_disclaimer: "Esto solo cambia la compatibilidad con el catálogo de referencia. No diagnostica el vehículo.",
    btn_submit_followup: "Registrar seguimiento y actualizar candidatos",
    mechanic_evidence_heading: "Evidencia reportada por el mecánico",
    case_integrity_heading: "Integridad del caso",
    hashes_disclaimer: "Los hashes comprueban la integridad de los datos recibidos. La identidad del productor y la procedencia de la captura requieren evidencia independiente.",
    footer_tagline: "Revisión local del caso",

    scenario_power_drop: "Caída de alimentación del módulo",
    scenario_message_loss: "Pérdida de mensajes de transporte",
    scenario_recovery_incomplete: "Recuperación incompleta",
    scenario_nominal_exchange: "Intercambio normal",
    scenario_partial_capture: "Captura parcial",
    scenario_divergent_trace: "Traza divergente",

    judge_q_intake: "¿Puede un mecánico cargar un caso respondiendo preguntas?",
    judge_a_intake: "Probar datos del taller",
    judge_q_nominal: "¿Cómo se ve un intercambio normal?",
    judge_q_power_drop: "¿Qué eventos muestran que el módulo reinició?",
    judge_q_message_loss: "¿Puede volver la comunicación sin un reinicio registrado?",
    judge_a_message_loss: "Probar caso 2",
    judge_q_recovery_incomplete: "¿Puede empezar la recuperación mientras el módulo sigue sin estar listo?",
    judge_q_partial_capture: "¿Qué podemos decir si la grabación termina por timeout?",
    judge_q_divergent_trace: "¿Qué pasa si la traza no coincide con ninguna firma?",
    open_prefix: "Abrir {name}",

    record_empty: "No hay observaciones del mecánico.",
    record_dtcs_label: "Códigos reportados",
    record_none: "Ninguno",
    record_scanner_label: "Informe del escáner",
    record_freeze_frame_label: "Instantánea",
    record_history_label: "Historial",

    bench_no_trace: "Sin traza",
    bench_unavailable: "No disponible",
    bench_h0: "Intercambio normal",
    bench_h1: "Módulo reiniciado",
    bench_h2: "Transporte recuperado",
    bench_h3: "Módulo todavía no listo",
    bench_incomplete: "Traza incompleta",
    bench_out_of_catalogue: "Fuera del catálogo",
    bench_unresolved: "Sin resolver",

    finding_recovered_no_restart: "La comunicación volvió sin un reinicio registrado",
    finding_context_template: "Después de “{event}”, {ids} seguían siendo posibles. El siguiente evento separó sus predicciones.",
    finding_context_fallback: "El evento observado separó las predicciones registradas.",
    finding_step_template: "Observado en el evento {seq} · respalda {match}",
    match_label: "Coincide con la traza simulada",
    compatible_label: "Compatible con la pista de este catálogo",
    incompatible_label: "No compatible con la pista de este catálogo",
    event_details_label: "Detalles del evento",

    integrity_verified: "Integridad verificada",
    integrity_warning: "Advertencia de evidencia",
    seal_ok: "Verificado",
    seal_failed: "Falló",
    chain_ok: "Verificada",
    chain_unavailable: "No disponible",
    hypotheses_mismatch: "Las descripciones de hipótesis de este caso difieren del catálogo de referencia.",
    scope_default: "Predicciones registradas en el caso",
    mismatch_prefix: "La evaluación guardada era distinta; se muestra el resultado recalculado. ",
    catalogue_warning_prefix: "Las descripciones guardadas difieren del catálogo de referencia. ",
    integrity_fallback_prefix: "La cadena de eventos no está disponible; esto se recalculó solo con los datos registrados. ",
    bench_status_no_recompute: "No se puede recalcular esta evaluación con los campos públicos disponibles.",
    bench_status_seal_invalid: "No disponible porque el sello o el esquema del caso no pasó la verificación.",
    bench_status_no_trace: "Este caso no tiene una traza del host registrada.",
    bench_status_no_trace_with_probe: " El próximo evento diferenciador es la secuencia simulada {seq}.",
    bench_status_integrity_failed: "La integridad de los eventos del host no pasó la verificación.",
    bench_status_next_event: "El próximo evento diferenciador es la secuencia simulada {seq}.",
    bench_status_matched: "La firma simulada completa coincide con {match}; no se pidió otro evento.",
    bench_status_no_signature_match: "La traza no coincide con las firmas de referencia; no se seleccionó otra prueba.",
    bench_status_no_more_events: "La evaluación recalculada no tiene otro evento diferenciador para este prefijo.",

    followup_round_template: "Ronda {n}: {text}",
    followup_limit_reached: "Se alcanzó el límite de rondas de seguimiento.",
    followup_previous_preserved: "Los seguimientos anteriores del mecánico se conservan abajo.",
    followup_update_note: "La actualización de compatibilidad se limita al catálogo de referencia.",

    checking_integrity: "Comprobando la integridad del caso…",
    file_too_large: "Elegí un archivo de caso de 1 MiB o menos.",
    review_timeout: "La revisión del caso agotó el tiempo.",
    previous_case_still_open: " El caso anterior sigue abierto.",
    case_opened: "Caso abierto.",
    case_opened_with_limitations: "Caso abierto con limitaciones de evidencia.",
    workshop_case_supported: "Diagnóstico de taller respaldado",
    workshop_case_plan: "Este caso de taller sellado contiene mediciones, inspección y validación de reparación; no es una traza simulada del host.",

    preparing_pdf: "Preparando el PDF…",
    pdf_generated: "PDF generado.",
    pdf_timeout: "La generación del PDF agotó el tiempo.",

    sealing_followup: "Sellando el seguimiento reportado por el mecánico…",
    followup_sealed: "Seguimiento sellado y caso actualizado.",
    followup_sealed_with_limitations: "Seguimiento sellado con limitaciones de evidencia.",
    followup_timeout: "El seguimiento agotó el tiempo. El caso anterior sigue abierto.",

    draft_ready_openai: "Borrador de OpenAI listo para revisar.",
    draft_ready_local: "Borrador local listo para revisar.",

    finish_review_before_preset: "Terminá de revisar el borrador actual antes de cargar un preset.",
    sample_answers_need_empty_form: "Las respuestas de ejemplo están disponibles cuando el cuestionario está vacío.",
    sample_symptom: "El escáner perdió brevemente la comunicación con el módulo de control.",
    sample_conditions: "Contacto puesto durante un escaneo de diagnóstico.",
    sample_scanner_message_loss: "La primera solicitud agotó el tiempo. No pude saber si el módulo se reinició.",
    sample_scanner_other: "El módulo volvió a responder después de la segunda solicitud.",
    sample_loaded_case2: "Se cargaron las respuestas del caso 2. Prepará el borrador y confirmalo para ver qué revela la traza.",
    sample_loaded_practice: "Se cargaron respuestas de práctica. Editalás o prepará un borrador.",

    evaluating_record: "Evaluando el registro confirmado…",
    preparing_draft: "Preparando tu borrador…",
    source_workshop_simulated: "DATOS DEL TALLER · HOST SIMULADO",
    source_workshop: "DATOS DEL TALLER",
    evaluation_complete: "Evaluación completa. Podés guardar el caso sellado o descargar su PDF.",
    step_timeout_retry: "Este paso agotó el tiempo. Podés reintentarlo.",

    source_simulated_demo: "DEMO SIMULADA DEL HOST",
    source_imported_case: "CASO IMPORTADO",
    source_followup: "SEGUIMIENTO DEL MECÁNICO · OBSERVACIÓN REPORTADA",

    choose_a_clue: "Elegir una pista",
    demos_available_template: "Hay {n} escenarios simulados del host disponibles.",
    demos_unavailable: "Los escenarios del host no están disponibles. Igual podés abrir un caso JSON.",
    simulated_prefix: "Simulado: {name}",
  },
};

let lang = localStorage.getItem("rw-lang") === "es" ? "es" : "en";

function t(key, vars) {
  const dict = STRINGS[lang] || STRINGS.en;
  let value = Object.hasOwn(dict, key) ? dict[key] : STRINGS.en[key];
  if (value === undefined) return key;
  if (vars) {
    for (const [name, replacement] of Object.entries(vars)) {
      value = value.replaceAll(`{${name}}`, replacement);
    }
  }
  return value;
}

const scenarioKeys = {
  power_drop: "scenario_power_drop",
  message_loss: "scenario_message_loss",
  recovery_incomplete: "scenario_recovery_incomplete",
  nominal_exchange: "scenario_nominal_exchange",
  partial_capture: "scenario_partial_capture",
  divergent_trace: "scenario_divergent_trace",
};

function scenarioName(name) {
  return t(scenarioKeys[name]);
}

const judgeQuestions = () => [
  {question: t("judge_q_intake"), action: t("judge_a_intake")},
  {question: t("judge_q_nominal"), scenario: "nominal_exchange"},
  {question: t("judge_q_power_drop"), scenario: "power_drop"},
  {question: t("judge_q_message_loss"), scenario: "message_loss", action: t("judge_a_message_loss"), intake: true},
  {question: t("judge_q_recovery_incomplete"), scenario: "recovery_incomplete"},
  {question: t("judge_q_partial_capture"), scenario: "partial_capture"},
  {question: t("judge_q_divergent_trace"), scenario: "divergent_trace"},
];

let currentFile = null;
let busy = false;
let originalAnswers = null;
let intakeReceiptId = null;
let aiAvailable = false;
let followupDefinitions = [];
let followupRoundLimit = 8;
let lastDemos = [];
let lastView = null;
let lastSource = null;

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
  byId("open-message-loss").disabled = value;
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
  if (!record && !observations.length) fields.append(element("p", t("record_empty")));
  if (!record) return;
  const details = element("dl", undefined, "record");
  function add(label, value, format = "dd") {
    const definition = element("dd");
    if (format === "pre") definition.append(element("pre", value));
    else definition.textContent = value;
    details.append(element("dt", label), definition);
  }
  add(t("record_dtcs_label"), record.dtcs.join(", ") || t("record_none"));
  if (record.scanner_report) add(t("record_scanner_label"), record.scanner_report);
  if (record.freeze_frame) add(t("record_freeze_frame_label"), record.freeze_frame, "pre");
  for (const item of record.measurements) add(item.name, [item.value, item.unit].filter(Boolean).join(" "));
  for (const item of record.history) add(t("record_history_label"), item);
  fields.append(details);
}

function populateWorkshopIntake(payload) {
  const observations = payload.observations?.filter(item => item.source === "mechanic") || [];
  const record = payload.mechanic_record || {};
  const fields = {
    symptom: observations[0]?.text || "",
    conditions: observations.slice(1, 2).map(item => item.text).join(" "),
    dtcs: Array.isArray(record.dtcs) ? record.dtcs.join(", ") : "",
    scanner: record.scanner_report || "",
    "freeze-frame": record.freeze_frame ? JSON.stringify(record.freeze_frame) : "",
    "measurement-name": record.measurements?.[0]?.name || "",
    "measurement-value": record.measurements?.[0]?.value || "",
    "measurement-unit": record.measurements?.[0]?.unit || "",
    history: Array.isArray(record.history) ? record.history.join(" ") : "",
  };
  for (const [id, value] of Object.entries(fields)) setValue(id, value);
}

function benchResult(assessment, verification, caseType) {
  if (caseType === "workshop-study") return t("workshop_case_supported");
  if (verification.bench_event_count === 0) return t("bench_no_trace");
  if (!verification.valid || !assessment) return t("bench_unavailable");
  const results = {
    H0: t("bench_h0"), H1: t("bench_h1"), H2: t("bench_h2"), H3: t("bench_h3"),
  };
  if (Object.hasOwn(results, assessment.matched_hypothesis)) {
    return results[assessment.matched_hypothesis];
  }
  if (assessment.candidate_prefixes?.length) return t("bench_incomplete");
  if (Array.isArray(assessment.candidate_prefixes)) return t("bench_out_of_catalogue");
  return t("bench_unresolved");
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
    setText("finding-title", recoveredWithoutRestart ? t("finding_recovered_no_restart") : result);
    setText("finding-context", preceding
      ? t("finding_context_template", {
          event: readableName(preceding.event_type),
          ids: [match, ...alternatives.map(([id]) => id)].join(" " + (lang === "es" ? "y" : "and") + " "),
        })
      : t("finding_context_fallback"));
    setText("finding-step", t("finding_step_template", {seq: step.sequence, match}));
    setText("finding-observed", readableName(observed.event_type));
    byId("finding-alternatives").replaceChildren(...alternatives.map(([id, prediction]) =>
      element("li", `${id} · ${readableName(prediction)}`)));
    byId("finding").hidden = false;
    return step.sequence;
  }
  return null;
}

function render(view, source) {
  lastView = view;
  lastSource = source;
  const {case_type: caseType, payload, sha256, verification, derived_bench_assessment: derivedBenchAssessment,
    bench_assessment_matches_events: assessmentMatchesEvents,
    hypothesis_catalogue_matches: hypothesisCatalogueMatches} = view;
  const events = payload.observations.filter(item => item.source === "bench");
  const assessment = derivedBenchAssessment;
  const match = verification.valid ? assessment?.matched_hypothesis : null;

  setText("source", source);
  setText("case-id", payload.case_id);
  if (caseType === "workshop-study") populateWorkshopIntake(payload);
  setText("integrity-badge", verification.valid ? t("integrity_verified") : t("integrity_warning"));
  byId("integrity-badge").classList.toggle("warn", !verification.valid);
  setText("seal", verification.case_seal_ok ? t("seal_ok") : t("seal_failed"));
  setText("chain", verification.event_linkage_ok && verification.event_integrity_ok ? t("chain_ok") : t("chain_unavailable"));
  setText("event-count", verification.bench_event_count);
  const result = benchResult(assessment, verification, caseType);
  setText("lab-result", result);
  const pivotalSequence = renderFinding(assessment, events, match, result);
  setText("digest", sha256);
  byId("issues").replaceChildren(...verification.issues.map(issue => element("li", issue)));
  byId("issues").hidden = verification.issues.length === 0;

  setText("decision", payload.decision);
  setText("scope", payload.decision_scope);
  setText("next", payload.next_observation);
  setText("assessment", hypothesisCatalogueMatches === false
    ? t("hypotheses_mismatch")
    : assessment?.scope || t("scope_default"));
  const probe = assessment?.next_bench_probe;
  const probeStatus = byId("bench-plan-status");
  const probeRequest = byId("bench-plan-request");
  const predictions = byId("bench-plan-predictions");
  const mismatch = assessmentMatchesEvents === false ? t("mismatch_prefix") : "";
  const catalogueWarning = hypothesisCatalogueMatches === false ? t("catalogue_warning_prefix") : "";
  const warningPrefix = `${catalogueWarning}${mismatch}`;
  const integrity = verification.valid ? "" : t("integrity_fallback_prefix");

  function predictionItems() {
    const hypothesesById = new Map(payload.hypotheses.map(item => [item.id, item]));
    return Object.entries(probe.predictions).map(([id, eventType]) => {
      const hypothesis = hypothesesById.get(id);
      const description = hypothesis && hypothesisCatalogueMatches !== false
        ? `${id} (${readableName(hypothesis.mechanism)})` : id;
      return element("li", `${description}: ${readableName(eventType)}`);
    });
  }

  predictions.replaceChildren();
  if (caseType === "workshop-study") {
    setText("bench-plan-status", t("workshop_case_plan"));
    probeRequest.hidden = true;
  } else if (!assessment) {
    setText("bench-plan-status", `${warningPrefix}${t("bench_status_no_recompute")}`);
    probeRequest.hidden = true;
  } else if (!verification.case_seal_ok || !verification.case_schema_ok) {
    setText("bench-plan-status", t("bench_status_seal_invalid"));
    probeRequest.hidden = true;
  } else if (verification.bench_event_count === 0) {
    setText("bench-plan-status", `${warningPrefix}${t("bench_status_no_trace")}` +
      (probe ? t("bench_status_no_trace_with_probe", {seq: probe.sequence}) : ""));
    setText("bench-plan-request", `${assessment.requested_experiment} ${assessment.reason}`);
    probeRequest.hidden = false;
    if (probe) predictions.replaceChildren(...predictionItems());
  } else if (!verification.valid) {
    setText("bench-plan-status", `${warningPrefix}${integrity}${t("bench_status_integrity_failed")}`);
    probeRequest.hidden = true;
  } else if (probe) {
    setText("bench-plan-status", `${warningPrefix}${integrity}${t("bench_status_next_event", {seq: probe.sequence})}`);
    setText("bench-plan-request", `${assessment.requested_experiment} ${assessment.reason}`);
    probeRequest.hidden = false;
    predictions.replaceChildren(...predictionItems());
  } else if (assessment.matched_hypothesis) {
    setText("bench-plan-status", `${warningPrefix}${t("bench_status_matched", {match: assessment.matched_hypothesis})}`);
    probeRequest.hidden = true;
  } else if (assessment.candidate_prefixes.length === 0) {
    setText("bench-plan-status", `${warningPrefix}${t("bench_status_no_signature_match")}`);
    probeRequest.hidden = true;
  } else {
    setText("bench-plan-status", `${warningPrefix}${t("bench_status_no_more_events")}`);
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
    if (matched) labels.append(element("span", t("match_label"), "match-label"));
    if (Array.isArray(payload.model_compatible_hypotheses)) {
      labels.append(element("span", retained ? t("compatible_label") : t("incompatible_label"), "match-label"));
    }
    card.append(labels, element("h4", readableName(item.mechanism)), element("p", item.prediction));
    return card;
  }));
  byId("events").replaceChildren(...events.map(event => {
    const row = element("li", undefined, event.sequence === pivotalSequence ? "pivotal" : "");
    const copy = element("div");
    const detail = element("details");
    detail.append(element("summary", t("event_details_label")), element("code", event.event_type));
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
    element("li", t("followup_round_template", {n: item.round_number, text: item.reported_text}))));
  const canFollowUp = verification.readable && verification.case_seal_ok &&
    followups.length < followupRoundLimit;
  byId("followup").hidden = !canFollowUp && followups.length === 0;
  byId("followup-submit").hidden = !canFollowUp;
  byId("followup-clue").value = "";
  byId("followup-submit").disabled = true;
  setText("followup-status", followups.length >= followupRoundLimit
    ? t("followup_limit_reached")
    : followups.length ? t("followup_previous_preserved")
      : t("followup_update_note"));
  byId("empty").hidden = true;
  byId("case").hidden = false;
  byId("case-id").focus();
}

async function openCase(getFile, source, trigger) {
  if (busy) return;
  setBusy(true);
  let opened = false;
  status(t("checking_integrity"));
  try {
    const file = await getFile();
    if (file.size > 1024 * 1024) throw new Error(t("file_too_large"));
    const response = await request("/api/review", file);
    const view = await response.json();
    render(view, source);
    currentFile = file;
    opened = true;
    status(view.verification.valid ? t("case_opened") : t("case_opened_with_limitations"));
  } catch (error) {
    const message = error.name === "TimeoutError" ? t("review_timeout") : error.message;
    status(currentFile ? message + t("previous_case_still_open") : message, true);
  } finally {
    setBusy(false);
    if (!opened) trigger.focus();
  }
}

byId("file").addEventListener("change", event => {
  const file = event.target.files[0];
  if (file) openCase(() => file, t("source_imported_case"), event.target);
  event.target.value = "";
});

byId("open-message-loss").addEventListener("click", event => {
  byId("scenario").value = "message_loss";
  openDemo("message_loss", event.currentTarget);
});

byId("demo").addEventListener("click", () => {
  const name = byId("scenario").value;
  openDemo(name, byId("demo"));
});

byId("pdf").addEventListener("click", async () => {
  if (busy || !currentFile) return;
  setBusy(true);
  status(t("preparing_pdf"));
  try {
    const response = await request("/api/pdf", currentFile);
    saveFile(await response.blob(), "case-report.pdf");
    status(t("pdf_generated"));
  } catch (error) {
    status(error.name === "TimeoutError" ? t("pdf_timeout") : error.message, true);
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
  setText("followup-status", t("sealing_followup"));
  try {
    const parent = JSON.parse(await currentFile.text());
    const response = await request("/api/followup", JSON.stringify({
      parent, clue_code: byId("followup-clue").value,
    }));
    const file = await response.blob();
    const view = await (await request("/api/review", file)).json();
    render(view, t("source_followup"));
    currentFile = file;
    status(view.verification.valid ? t("followup_sealed") : t("followup_sealed_with_limitations"));
  } catch (error) {
    setText("followup-status", error.name === "TimeoutError" ? t("followup_timeout") : error.message);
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
  setText("intake-step", review ? t("intake_step_2") : t("intake_step_1"));
  setText("intake-title", review ? t("intake_title_review") : t("intake_title_initial"));
  setText("intake-help", review ? t("intake_help_review") : t("intake_help_initial"));
  setText("intake-primary", review ? t("intake_primary_review") : t("intake_primary_initial"));
  byId("intake-confirm").hidden = !review;
  byId("intake-back").hidden = !review;
  byId("intake-sample").hidden = review;
  byId("intake-ai").hidden = review || !aiAvailable;
  intakeStatus(review ? (mode === "openai" ? t("draft_ready_openai") : t("draft_ready_local")) : "");
  byId("intake-title").focus();
}

byId("intake-back").addEventListener("click", () => {
  fillIntake(originalAnswers);
  originalAnswers = null;
  intakeReceiptId = null;
  intakeStage(null);
});

function loadSampleAnswers(scenario = "") {
  byId("intake-title").focus();
  if (originalAnswers !== null) {
    intakeStatus(t("finish_review_before_preset"), true);
    return;
  }
  const form = byId("intake-form");
  if ([...new FormData(form).values()].some(value => value.trim())) {
    intakeStatus(t("sample_answers_need_empty_form"), true);
    return;
  }
  fillIntake({
    symptom: t("sample_symptom"),
    conditions: t("sample_conditions"),
    dtcs: "U0100",
    scanner: scenario === "message_loss" ? t("sample_scanner_message_loss") : t("sample_scanner_other"),
  });
  if (scenario) byId("intake-scenario").value = scenario;
  intakeStatus(scenario ? t("sample_loaded_case2") : t("sample_loaded_practice"));
}

byId("intake-sample").addEventListener("click", () => loadSampleAnswers());

byId("intake-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (busy) return;
  const fields = Object.fromEntries(new FormData(event.target));
  const reviewing = originalAnswers !== null;
  const mode = event.submitter?.id === "intake-ai" ? "openai" : "local";
  const body = reviewing
    ? {confirmed: fields, scenario: byId("intake-scenario").value, receipt_id: intakeReceiptId}
    : {answers: fields, mode};
  setBusy(true);
  intakeStatus(reviewing ? t("evaluating_record") : t("preparing_draft"));
  try {
    const response = await request(reviewing ? "/api/evaluate" : "/api/draft", JSON.stringify(body));
    if (reviewing) {
      const file = await response.blob();
      const view = await (await request("/api/review", file)).json();
      render(view, body.scenario ? t("source_workshop_simulated") : t("source_workshop"));
      currentFile = file;
      intakeReceiptId = null;
      intakeStatus(t("evaluation_complete"));
      status(view.verification.valid ? t("case_opened") : t("case_opened_with_limitations"));
    } else {
      const {draft, receipt_id} = await response.json();
      fillIntake(draft);
      originalAnswers = fields;
      intakeReceiptId = receipt_id;
      intakeStage(mode);
    }
  } catch (error) {
    intakeStatus(error.name === "TimeoutError" ? t("step_timeout_retry") : error.message, true);
  } finally {
    setBusy(false);
  }
});

function openDemo(name, trigger) {
  openCase(async () => (await request("/api/demo/" + encodeURIComponent(name))).blob(),
           t("source_simulated_demo"), trigger);
}

function showJudgeQuestions(demos) {
  lastDemos = demos;
  const list = byId("judge-prompts");
  list.replaceChildren();
  for (const {question, scenario, action, intake} of judgeQuestions()) {
    if (scenario && !demos.includes(scenario)) continue;
    const row = element("li");
    const button = element("button", action || t("open_prefix", {name: scenarioName(scenario).toLowerCase()}));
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

function showCaseStudies(caseStudies) {
  const list = byId("case-study-list");
  list.replaceChildren();
  for (const item of caseStudies) {
    const row = element("li", undefined, "case-study-item");
    const copy = element("div");
    copy.append(element("strong", item.title));
    const link = element("a", item.markdown, "case-study-link");
    link.href = "https://github.com/annatchijova/FaultLab-Recovery-Witness/blob/main/" + encodeURI(item.markdown);
    link.target = "_blank";
    link.rel = "noopener";
    copy.append(link);
    const button = element("button", t("case_study_open"));
    button.type = "button";
    button.addEventListener("click", () => openCase(
      async () => (await request("/api/case-study/" + encodeURIComponent(item.id))).blob(),
      "WORKSHOP CASE STUDY",
      button));
    row.append(copy, button);
    list.append(row);
  }
  byId("case-studies").hidden = caseStudies.length === 0;
}

async function discoverDemos() {
  try {
    const {openai, scenarios: demos, case_studies: caseStudies, followups, followup_round_limit: roundLimit} =
      await (await request("/api/intake-options")).json();
    showJudgeQuestions(demos);
    showCaseStudies(caseStudies || []);
    if (document.documentElement.dataset.publicDemo === "true" &&
        caseStudies?.length && !currentFile) {
      const first = caseStudies[0];
      const trigger = byId("case-study-list").querySelector("button");
      openCase(
        async () => (await request("/api/case-study/" + encodeURIComponent(first.id))).blob(),
        "WORKSHOP CASE STUDY",
        trigger,
      );
    }
    byId("open-message-loss").hidden = document.documentElement.dataset.publicDemo !== "true" || !demos.includes("message_loss");
    aiAvailable = openai;
    followupDefinitions = followups;
    followupRoundLimit = roundLimit;
    rebuildFollowupOptions();
    byId("intake-ai").hidden = !openai || originalAnswers !== null;
    if (!demos.length) return;
    rebuildScenarioOptions(demos);
    byId("demos").hidden = false;
    if (!busy && !currentFile && !byId("status").textContent) {
      status(t("demos_available_template", {n: demos.length}));
    }
  } catch {
    if (!busy && !currentFile) status(t("demos_unavailable"));
  }
}

function rebuildFollowupOptions() {
  const emptyFollowup = element("option", t("option_choose_a_clue"));
  emptyFollowup.value = "";
  byId("followup-clue").replaceChildren(
    emptyFollowup,
    ...followupDefinitions.map(item => {
      const option = element("option", item.label);
      option.value = item.code;
      return option;
    }));
}

function rebuildScenarioOptions(demos) {
  byId("scenario").replaceChildren();
  byId("intake-scenario").replaceChildren(element("option", t("option_no_bench_trace")));
  byId("intake-scenario").firstChild.value = "";
  for (const name of demos) {
    const option = element("option", scenarioName(name));
    option.value = name;
    byId("scenario").append(option);
    const evaluationOption = option.cloneNode(true);
    evaluationOption.textContent = t("simulated_prefix", {name: option.textContent});
    byId("intake-scenario").append(evaluationOption);
  }
}

function applyStaticTranslations() {
  document.documentElement.lang = lang;
  for (const node of document.querySelectorAll("[data-i18n]")) {
    node.textContent = t(node.getAttribute("data-i18n"));
  }
  for (const node of document.querySelectorAll("[data-i18n-placeholder]")) {
    node.placeholder = t(node.getAttribute("data-i18n-placeholder"));
  }
  if (document.documentElement.dataset.publicDemo === "true") {
    byId("local-badge-text").textContent = t("badge_public");
    document.querySelector('[data-i18n="workspace_title"]').textContent = t("public_title");
    document.querySelector('[data-i18n="workspace_intro"]').textContent = t("public_intro");
  }
  byId("lang-toggle").textContent = lang === "en" ? "ES" : "EN";
}

function setLanguage(next) {
  lang = next;
  localStorage.setItem("rw-lang", lang);
  applyStaticTranslations();
  showJudgeQuestions(lastDemos);
  rebuildFollowupOptions();
  rebuildScenarioOptions(lastDemos);
  if (lastView) render(lastView, lastSource);
}

byId("lang-toggle").addEventListener("click", () => setLanguage(lang === "en" ? "es" : "en"));

applyStaticTranslations();
showJudgeQuestions([]);
discoverDemos();

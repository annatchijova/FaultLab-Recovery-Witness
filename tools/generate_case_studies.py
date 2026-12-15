"""Generate deterministic sealed JSON files for the two workshop case studies."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from verify_case import CANONICALIZE_VERSION, _seal


def document(payload):
    return {
        "schema_version": "sealed-case-study.v1",
        "canonicalize_version": CANONICALIZE_VERSION,
        "payload": payload,
        "sha256": _seal(payload),
    }


CASES = {
    "workshop-ecu-ground-connection": {
        "schema_version": "case-study.v1",
        "case_id": "WORKSHOP-ecu-ground-connection",
        "title": "Intermittent ECU failure caused by a defective ground connection",
        "markdown_path": "cases/Case 1 — Intermittent ECU failure caused by a defective ground connection.md",
        "data_classification": "Synthetic workshop case",
        "decision": "SUPPORTED",
        "decision_scope": "The recorded measurements, inspection and post-repair validation support the stated workshop diagnosis.",
        "next_observation": "No additional diagnostic observation is required for this workshop case; the validation period was completed.",
        "summary": "High-resistance ECU ground connection reduced effective supply voltage and interrupted ECU communication.",
        "observations": [
            {"source": "mechanic", "text": "Volkswagen Golf 1.4 TSI, 2017: intermittent engine power loss and EPC warning."},
            {"source": "mechanic", "text": "ECU communication failed while ABS, body control and instrument cluster communication remained available; DTC U0100 was recorded."},
            {"source": "mechanic", "text": "During the incident, ECU ground voltage rose to 4.76 V and effective ECU supply voltage fell to 9.13 V."},
            {"source": "mechanic", "text": "Oscilloscope timing showed the ground rise before the approximately 3.8 second ECU communication interruption."},
            {"source": "mechanic", "text": "Physical inspection found oxidation and insufficient mechanical contact at the ECU ground connection."},
        ],
        "mechanic_record": {
            "schema_version": "mechanic-record.v1",
            "source": "mechanic",
            "epistemic_status": "reported_by_mechanic_not_verified",
            "dtcs": ["U0100"],
            "scanner_report": "ECU communication loss with other monitored modules still available.",
            "freeze_frame": None,
            "measurements": [
                {"name": "ECU ground voltage during incident", "value": "4.76", "unit": "V"},
                {"name": "Effective ECU supply during incident", "value": "9.13", "unit": "V"},
                {"name": "ECU communication interruption", "value": "3.8", "unit": "s"},
            ],
            "history": ["Ground connection cleaned and secured; 85 km road validation and 20 start cycles completed with zero recurrence."],
        },
        "hypotheses": [
            {"id": "H1", "mechanism": "defective_ecu_ground_connection", "prediction": "A ground voltage rise should coincide with reduced effective ECU supply and communication loss."},
            {"id": "H2", "mechanism": "general_can_network_failure", "prediction": "A general network fault should affect other monitored modules as well."},
            {"id": "H3", "mechanism": "internal_ecu_hardware_failure", "prediction": "An internal fault would not be expected to align with an external ground abnormality."},
        ],
        "evidence": [
            {"label": "Electrical measurement", "observed": "ECU ground voltage rose to 4.76 V while battery voltage remained stable."},
            {"label": "Synchronized timing", "observed": "Ground abnormality preceded the communication interruption."},
            {"label": "Repair validation", "observed": "Ground voltage returned to 0.03–0.06 V and no recurrence was recorded."},
        ],
        "repair_validation": ["Ground connection restored and secured", "85 km road test", "20 engine start cycles", "Zero ECU communication interruptions", "Zero EPC or U0100 recurrence"],
    },
    "workshop-starter-relay-contacts": {
        "schema_version": "case-study.v1",
        "case_id": "WORKSHOP-starter-relay-contacts",
        "title": "Intermittent starting failure caused by degraded starter relay contacts",
        "markdown_path": "cases/Case 2 — Intermittent starting failure caused by degraded starter relay contacts.md",
        "data_classification": "Synthetic workshop case",
        "decision": "SUPPORTED",
        "decision_scope": "The recorded voltage measurements, component inspection and post-repair validation support the stated workshop diagnosis.",
        "next_observation": "No additional diagnostic observation is required for this workshop case; the validation period was completed.",
        "summary": "Degraded starter relay contacts created excessive voltage drop and prevented sufficient solenoid voltage during intermittent no-crank attempts.",
        "observations": [
            {"source": "mechanic", "text": "Ford Focus 2.0, 2018: intermittent no-crank condition with normal cluster illumination and an occasional relay click."},
            {"source": "mechanic", "text": "The start request was authorized, the PCM commanded the starter relay and engine speed remained at 0 RPM during the failure."},
            {"source": "mechanic", "text": "During the unsuccessful attempt, relay input was 12.31 V but relay output was 2.14 V; voltage drop across closed contacts was 10.17 V."},
            {"source": "mechanic", "text": "A subsequent successful start showed 10.61 V at relay output and approximately 235 RPM."},
            {"source": "mechanic", "text": "Inspection found degraded and pitted electrical contacts inside the starter relay."},
        ],
        "mechanic_record": {
            "schema_version": "mechanic-record.v1",
            "source": "mechanic",
            "epistemic_status": "reported_by_mechanic_not_verified",
            "dtcs": [],
            "scanner_report": "Start authorization and PCM starter relay command were present; engine speed remained at 0 RPM during failure.",
            "freeze_frame": None,
            "measurements": [
                {"name": "Starter relay input during failure", "value": "12.31", "unit": "V"},
                {"name": "Starter relay output during failure", "value": "2.14", "unit": "V"},
                {"name": "Voltage drop across closed relay contacts", "value": "10.17", "unit": "V"},
            ],
            "history": ["Starter relay replaced; 15 cold starts, 25 warm starts and three overnight periods completed with zero recurrence."],
        },
        "hypotheses": [
            {"id": "H1", "mechanism": "degraded_starter_relay_contacts", "prediction": "A large voltage drop should appear across the activated relay contacts while the command is present."},
            {"id": "H2", "mechanism": "immobilizer_or_pcm_authorization_failure", "prediction": "The start authorization or relay activation command should be absent."},
            {"id": "H3", "mechanism": "starter_motor_failure", "prediction": "The starter should fail even when adequate solenoid voltage is restored."},
        ],
        "evidence": [
            {"label": "Control path", "observed": "Authorization and PCM relay activation command were recorded."},
            {"label": "Electrical measurement", "observed": "10.17 V dropped across the closed relay contacts during failure."},
            {"label": "Repair validation", "observed": "Relay replacement restored operation across 40 starts and three overnight periods."},
        ],
        "repair_validation": ["Starter relay replaced", "15 cold starts", "25 warm starts", "Three overnight parking periods", "Zero unsuccessful starts"],
    },
}


def main():
    directory = ROOT / "cases"
    for name, payload in CASES.items():
        path = directory / f"{name}.json"
        path.write_text(json.dumps(document(payload), ensure_ascii=True, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()

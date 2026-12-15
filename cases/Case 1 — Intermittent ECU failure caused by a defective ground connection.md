## Vehicle information

- Vehicle: Volkswagen Golf 1.4 TSI, 2017.
- Mileage: 118,400 km.
- Incident: Intermittent engine power loss and ECU communication failure.
- Data classification: Synthetic workshop case.

## Customer complaint

The customer reported intermittent engine power loss while driving, accompanied by an EPC warning on the instrument cluster. The engine occasionally became unresponsive to accelerator input for approximately three to five seconds before recovering spontaneously.

The problem occurred more frequently after the engine reached operating temperature and when driving on uneven roads.

## Initial workshop observations

During a routine road test, the technician reproduced the symptom twice.

The diagnostic scanner lost communication with the engine control module while communication with the ABS, body control module and instrument cluster remained available.

The instrument cluster and ABS module recorded DTC `U0100`, indicating lost communication with the ECM/PCM.

Battery charging voltage remained between 13.8 V and 14.1 V.

## Diagnostic investigation

The technician connected a multichannel automotive oscilloscope to monitor ECU supply voltage, ECU ground potential and CAN bus activity.

Under normal operating conditions:

- Battery voltage: 14.02 V.
- ECU positive supply relative to battery negative: 13.94 V.
- ECU ground voltage drop: 0.04 V.
- CAN communication: normal.

During the reproduced incident:

- Battery voltage: 13.98 V.
- ECU positive supply relative to battery negative: 13.89 V.
- ECU ground voltage relative to battery negative: 4.76 V.
- Effective voltage across ECU supply and ground: 9.13 V.
- ECU communication interruption: approximately 3.8 seconds.
- Communication between other modules remained available.

The synchronized recording showed that the abnormal ground voltage rise preceded the loss of ECU communication.

Physical inspection revealed oxidation and insufficient mechanical contact at the ECU ground connection.

## Hypothesis evaluation

**Battery or alternator failure:** Not supported. Battery terminal voltage remained stable throughout the incident.

**General CAN network failure:** Not supported by the captured event. Communication between other monitored modules remained available.

**Internal ECU hardware failure:** Less strongly supported than the external ground fault. The ECU interruption coincided with a measurable abnormality in its external electrical supply conditions.

**Defective ECU ground connection:** Strongly supported by synchronized measurements, physical inspection and subsequent repair results.

## Repair

The technician restored the defective ground connection, removed oxidation and secured the terminal according to the applicable manufacturer procedure.

The ECU was not replaced or reprogrammed.

## Post-repair validation

- ECU ground voltage drop: 0.03–0.06 V.
- ECU supply voltage: 13.7–14.2 V.
- Road testing: 85 km.
- Engine start cycles: 20.
- Repeated testing under previously associated operating conditions.
- ECU communication interruptions: zero.
- EPC warning recurrence: zero.
- DTC U0100 recurrence: zero.

## Final diagnosis

Intermittent high resistance at the ECU ground connection caused an abnormal rise in ground potential, reducing the effective ECU supply voltage and interrupting module operation and communication.

The restoration of the ground connection eliminated the observed electrical abnormality and prevented recurrence during post-repair validation.

## Recovery Witness assessment

- Root cause: Defective ECU ground connection.
- Failure mechanism: Intermittent ground resistance and effective supply voltage reduction.
- Recovery mechanism: Restoration of stable electrical ground.
- Evidence strength: High.
- Diagnostic disposition: Supported by measurements and repair validation.
- Internal ECU reboot: Not independently established.
- Repair outcome: Successful within the observed validation period.

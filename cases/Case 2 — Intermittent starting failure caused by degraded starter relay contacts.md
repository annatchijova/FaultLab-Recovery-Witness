## Vehicle information

- Vehicle: Ford Focus 2.0, 2018.
- Mileage: 96,200 km.
- Incident: Intermittent no-crank condition.
- Data classification: Synthetic workshop case.

## Customer complaint

The customer reported that the vehicle occasionally failed to start after being parked overnight.

The instrument cluster illuminated normally, but the starter motor did not engage. A clicking sound was occasionally heard from the engine compartment.

After two or three attempts, the vehicle generally started normally.

Once running, the engine operated without noticeable abnormalities.

## Initial workshop observations

The technician reproduced the failure during routine workshop intake.

The diagnostic scanner confirmed that:

- The ignition start request was received.
- The immobilizer authorized engine starting.
- The transmission position permitted starting.
- The PCM issued a starter relay activation command.
- Engine speed remained at 0 RPM during the unsuccessful attempt.

The starter relay produced an audible click, but the starter motor did not engage.

## Diagnostic investigation

The technician monitored battery voltage, starter relay input voltage, relay output voltage and starter solenoid control voltage during unsuccessful and successful start requests.

During the unsuccessful start request:

- Battery terminal voltage: 12.38 V.
- Starter relay power input: 12.31 V.
- Voltage across the activated relay coil: 11.98 V.
- Starter relay output: 2.14 V.
- Starter solenoid control terminal: 2.08 V.
- Voltage drop across closed relay contacts: 10.17 V.
- Engine speed: 0 RPM.

During a subsequent successful start request:

- Battery terminal voltage during cranking: 10.81 V.
- Starter relay power input: 10.74 V.
- Starter relay output: 10.61 V.
- Starter solenoid control terminal: 10.55 V.
- Voltage drop across closed relay contacts: 0.13 V.
- Engine speed during cranking: approximately 235 RPM.

The synchronized measurements established that the relay received both power and an activation command during the unsuccessful attempt, but failed to deliver sufficient voltage to the starter solenoid.

After removal, inspection of the defective relay revealed degraded and pitted electrical contacts.

## Hypothesis evaluation

**Immobilizer authorization failure:** Contradicted by the recorded authorization and starter activation command.

**Missing PCM start command:** Contradicted by the captured activation signal.

**Battery failure:** Not supported as the primary cause of the captured event. Battery voltage remained available at the relay input during the unsuccessful attempt.

**Starter motor failure:** Not supported as the primary explanation. The starter motor operated normally when adequate control voltage reached the solenoid.

**Defective starter relay contacts:** Strongly supported by the abnormal voltage drop across the activated relay, physical inspection and repair validation.

## Repair

The technician replaced the defective starter relay with a manufacturer-compatible component.

No battery, starter motor, immobilizer or PCM replacement was performed.

No software updates or module reprogramming were required.

## Post-repair validation

- Starter relay contact voltage drop: 0.08–0.15 V.
- Starter solenoid control voltage: consistent with available battery voltage during cranking.
- Cold start cycles: 15.
- Warm start cycles: 25.
- Overnight parking periods: three.
- Unsuccessful start attempts: zero.
- Intermittent no-crank recurrence: zero.

## Final diagnosis

Degraded starter relay contacts created intermittent high electrical resistance, preventing sufficient voltage from reaching the starter solenoid despite valid start authorization and relay activation.

Replacing the relay restored reliable electrical continuity and normal starter operation.

## Recovery Witness assessment

- Root cause: Degraded starter relay contacts.
- Failure mechanism: Excessive voltage drop across activated relay contacts.
- Recovery mechanism: Restoration of electrical continuity through relay replacement.
- Evidence strength: High.
- Diagnostic disposition: Supported by electrical measurements, component inspection and repair validation.
- Electronic control modules: Operating as expected within the captured start sequence.
- Repair outcome: Successful within the observed validation period.

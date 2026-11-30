"""Fixed hypothesis descriptions for the current host reference catalogue."""

HYPOTHESIS_IDS = ("H0", "H1", "H2", "H3")


def hypotheses():
    """Return a fresh copy of the versioned public hypothesis catalogue."""

    return [
        {
            "id": "H0",
            "mechanism": "nominal_diagnostic_exchange",
            "prediction": "A diagnostic response should be followed by a ready-state event.",
        },
        {
            "id": "H1",
            "mechanism": "module_power_drop",
            "prediction": "A power interruption should be followed by module initialization evidence.",
        },
        {
            "id": "H2",
            "mechanism": "transport_message_loss",
            "prediction": "Message loss should produce timeouts without module initialization evidence.",
        },
        {
            "id": "H3",
            "mechanism": "incomplete_module_recovery",
            "prediction": "An interrupted persistent transition may leave recovery evidence without a healthy ready state.",
        },
    ]

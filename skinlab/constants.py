"""Shared constants for collection, export, and documentation."""

APP_ID_CS2 = 730
CURRENCY = "USD"
USER_AGENT = (
    "SKINLAB-research/1.0 (educational read-only CS2 market research; "
    "no trading; no account automation)"
)

DEFAULT_MARKET_HASH_NAMES = [
    "AK-47 | Redline (Field-Tested)",
    "AK-47 | Redline (Minimal Wear)",
    "AWP | Asiimov (Field-Tested)",
    "M4A1-S | Printstream (Field-Tested)",
    "Revolution Case",
    "Kilowatt Case",
    "Dreams & Nightmares Case",
    "Fracture Case",
]

DISCLAIMER = (
    "Descriptive research and educational analysis only. Figures are historical "
    "or current public observations, not forecasts. This export is not a "
    "real-money trading recommendation and must not be used to automate "
    "purchases, sales, case opening, or account actions."
)

SCHEMA_NOTE = (
    "PROVISIONAL schema 1.0. The shared schema.json integration contract was "
    "not found in the repository, workspace, uploads, or project store. "
    "research_data.json validates against schema.provisional.json only. "
    "If the real schema.json is supplied later, regenerate the export against "
    "that file and do not treat this provisional contract as the shared one."
)

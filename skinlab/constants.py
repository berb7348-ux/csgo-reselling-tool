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
    "PROVISIONAL research snapshot 1.0 uses schema.provisional.json. "
    "The separate historical chart archive uses schema.json."
)

# Skinport caches /items and /sales/history for 5 minutes and asks clients to
# wait a little longer than the cache window. 330 seconds is 5.5 minutes.
SKINPORT_MIN_INTERVAL_SECONDS = 330
WAXPEER_MIN_INTERVAL_SECONDS = 120
REFRESH_MIN_INTERVAL_SECONDS = SKINPORT_MIN_INTERVAL_SECONDS
LIVE_HISTORY_LIMIT = 12
BYMYKEL_CACHE_TTL_SECONDS = 24 * 60 * 60

ITEM_KINDS = (
    "skin",
    "case",
    "sticker",
    "agent",
    "music_kit",
    "patch",
    "graffiti",
    "charm",
    "collectible",
    "key",
    "container",
    "highlight",
    "other",
)

RESEARCH_CATEGORY_QUOTAS = {
    "sticker": 3,
    "agent": 2,
    "music_kit": 2,
    "patch": 2,
    "graffiti": 2,
    "charm": 2,
    "collectible": 1,
    "container": 2,
}

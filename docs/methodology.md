# Research methodology

This methodology is for descriptive research and education. It is not a trading system.

## Supply and demand

Observed inputs:

- marketplace listing quantity (Skinport, Waxpeer)
- completed-sale volume on Skinport windows
- current and historical concurrent players
- collection / crate availability from game-file metadata

Interpretation rules:

- Listing quantity is offered supply on one venue, not global item supply.
- Completed-sale volume is a demand-and-turnover proxy for that venue and window.
- Concurrent players describe the game's audience, not the number of buyers for a specific skin.
- A crate leaving or remaining in the active drop pool changes future supply, but this package does not estimate unbox counts.

Supply change is computed only when two listing-quantity snapshots exist. A single export stores current quantity and leaves change null.

Live refreshes keep a short gzipped history of catalog snapshots so later runs can compare listing quantities. The research export still reports change as null unless two quantity observations are present in that export.

## Community sentiment

Preferred inputs would be public posts with a documented API and permission to read them. Reddit was unavailable without credentials, so community sentiment is a recorded gap.

What is classified:

- official CS2 announcements from the Steam News API
- a small lexicon over the fetched title and excerpt

Labels: `positive`, `negative`, `neutral`, `mixed`. The score is `(positive_hits - negative_hits) / (positive_hits + negative_hits)` when any lexicon hit exists, otherwise `0`.

This is announcement tone, not a survey of traders.

## Player population trends

- Current players: Steam `GetNumberOfCurrentPlayers` for app 730
- History: Steam Charts chart points, exported as a downsampled chronological series

The analytics module can describe first-to-last change. Population moves can coincide with market regimes, but coincidence is not causation.

## Valve announcements and major economic changes

Official Steam announcements are stored with UTC timestamps. Historical economic events are documented from public reporting, not reconstructed as fake price ticks:

- 2018-03-29/30: Valve added a 7-day trade hold on CS:GO items, citing fraud and gambling. Contemporary reporting described a sharp drop in trading liquidity.
- 2018-06: Valve's action against OPSkins accounts removed a major third-party venue and locked items held by those bots.
- 2020-2021: pandemic-era player growth coincided with a broad skin-price boom, followed by a 2021 drawdown reported by market trackers.
- 2023-03-22: CS2 announcement; 2023-09-27: CS2 launch, with later reporting of a post-hype correction.
- 2025-07-16: Trade Protection, a 7-day re-trade lock with a reversal window.
- 2025-10-22: Covert skins became usable in trade-up contracts for knives and gloves. Contemporary reporting described a large overnight decline in high-tier item values and a rise in some Covert inputs.

These events belong in a research timeline. They are not converted into synthetic prices.

## Historical crashes and bubbles

A crash or bubble label requires a documented price series. This export does not include a long Steam sale tape, so it does not declare a current crash or bubble from missing history.

When a chronological completed-sale series is available, the volatility module reports:

- log-return sample standard deviation
- min and max of the supplied series
- `insufficient_history` when fewer than three prices exist

Skinport window medians are overlapping lookbacks. Comparing 90d / 30d / 7d / 24h medians is a coarse descriptive check, not daily realized volatility.

## Potential price manipulation

Public aggregates cannot prove wash trading, spoofing, or coordinated accumulation. The anomaly module only flags:

- listing max at least 10x listing min
- listing median and 7-day sale median differing by 2x or more
- 7-day sale max at least 5x the 7-day sale median
- 24-hour sale median differing from the 7-day median by 25% or more

Each item record states that no manipulation finding is made.

## Macroeconomic influences

Possible research channels, none of which are estimated here:

- USD purchasing power and inflation
- FX moves for CNY, EUR, and other venue currencies
- consumer risk appetite and competing speculative assets
- payment-rail or cash-out friction on third-party markets
- game-client population shocks after majors, operations, or engine updates

This export does not attach CPI, FX, or rates observations. That is a documented gap.

## Data reliability scoring

Each observation receives a 0-1 score from:

- source class (documented public API vs second-hand reference)
- missing price
- missing completed-sale volume
- outlier-sensitive statistics
- attribution completeness

Grades: high `>= 0.80`, medium `>= 0.60`, otherwise low.

## What this package will not do

- recommend buying or selling
- estimate a "fair" cash-out price
- simulate gambling or case opening
- automate Steam or marketplace accounts
- fill missing volume with zero or a guessed number

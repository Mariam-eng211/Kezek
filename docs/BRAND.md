# Kezek brand: logo and colours

## Logo

![Kezek logo](../app/static/kezek-logo.svg)

Four plots seen from above. Three are squares; the round one in apricot is the plot to check first.
That is what Kezek does, and what the name says: *кезек* means "turn" or "queue" in Kyrgyz. The
wordmark is set in Golos Text SemiBold, converted to shapes, so it looks the same everywhere.

| File | Use it for |
|---|---|
| `app/static/kezek-logo.svg` | Light backgrounds (deck, poster, documents) |
| `app/static/kezek-logo-white.svg` | Dark backgrounds and photos (the app's front page) |
| `app/static/kezek-mark.svg`, `kezek-mark.png` | Small spaces: browser tab, app icon, social avatar |

Leave space around the logo at least the width of one square. Do not recolour it, stretch it or add
effects. On a busy picture, use the white version over a dark area.

## Colours

Named after the place the product is for: pine and steppe from the Kyrgyz landscape, apricot from
the orchards of Batken.

| Name | Hex | Use |
|---|---|---|
| **Pine** | `#13261F` | Text, dark buttons, the logo |
| **Steppe** | `#F1F3EC` | Page background |
| **Sage** | `#E1E7DA` | Panels, table headers |
| **Reed** | `#C3CCBC` | Lines and borders |
| **Moss** | `#56655C` | Secondary text |
| **Apricot** | `#EE6A2E` | The logo's plot, sliders and selected controls. Use it sparingly: one apricot thing per screen or slide |
| **Field green** | `#2B6A4C` | Links, the ground station |

Signal colours, only for what the drones know (maps, charts, the farmer's to-do list):

| Meaning | Hex |
|---|---|
| Stress confirmed by a drone | `#C4472C` |
| Not checked yet, AI says check first | `#E3A33B` |
| Checked, healthy | `#4F9A5E` |
| Drone | `#2E63B0` |
| Ground link lost (alert) | `#B3261E` |

The colours are set in `.streamlit/config.toml` (the app theme) and `app/common.py` (`C`, for charts
and maps). Change both together.

## Type

One typeface: **Golos Text** (free, SIL Open Font License, with Cyrillic). Regular for text,
Medium for headings. In the deck: Golos Text if installed, otherwise Arial.

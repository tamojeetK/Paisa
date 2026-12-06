# Paisa

A private budget app for one person in India. Plan the month, log what you spend, and check "Can I buy this?" before buying anything. Money is in rupees with Indian digit grouping (₹1,23,456), dates are DD MMM YYYY, and the day is worked out in IST.

| Home | Where it went | Plan | Can I buy this? | Log a spend |
|---|---|---|---|---|
| ![Home](docs/screens/home.png) | ![Where it went](docs/screens/where-it-went.png) | ![Plan](docs/screens/plan.png) | ![Can I buy this?](docs/screens/can-i-buy.png) | ![Log a spend](docs/screens/log-a-spend.png) |

## How it works

- **Home** shows one number: what is left to spend this month, and how much that allows per day until month end.
- **The colour is the month's status.** It compares the money you can spend per day now with the daily amount the plan started with:
  - green, "On track": 85% or more of the planned daily amount
  - amber, "Getting tight": 60% to 85%
  - red, "Running low": under 60%, or "Over plan" once spending passes the month's limit

  ![Green, amber and red](docs/screens/status-colours.png)
- **Plan**: salary, bills and EMIs, savings (locked, never counted as spendable), and a limit for each category. A checklist tracks what has been set aside.
- **Can I buy this?** gives a verdict for a need or a wish, shows on a calendar how many days of spending the purchase eats, and lets you park a wish for later.
- **Log a spend**: a keypad entry that also works with a physical keyboard.
- **A new month** copies the plan, resets the ticks, drops finished EMIs and carries parked wishes.

## Data

- With cloud storage available, each month is one private document per user at `data/users/<uid>/m-YYYY-MM`.
- Without it, for example opened as a plain web page, the app falls back to `localStorage` in that browser only.
- Plan → Backup and restore copies a month as text, or restores one from text.
- Money is stored as whole paise (integers), never floating point.
- Reading bank SMS is not built yet. `sms-parser/` holds a synthetic test corpus and its schema. The rule for the parser: read on the device, keep only the parsed fields, never store the message text.

## Files

| Path | What it is |
|---|---|
| `index.html` | The whole app in one file. The money and date logic sits between `// <logic>` and `// </logic>` so tests can load it. |
| `tests/test_logic.mjs` | 68 checks of the logic: money parsing and formatting, IST dates, totals, status, verdicts, month rollover. |
| `tests/browser_check.py` | Clicks through every screen at 320, 360, 390, 414 and 1280 px wide; fails on page errors or sideways overflow. |
| `tests/status_check.py` | Renders the green, amber, red and over states. |
| `tests/mockdb.js` | A stand-in for the cloud storage API, so the tests run in a plain browser. |
| `sms-parser/` | Synthetic bank SMS cases and the JSON schema they follow. |
| `docs/screens/` | Screenshots made by the browser tests. |

## Run the tests

```sh
node tests/test_logic.mjs

pip install playwright
playwright install chromium        # or set CHROME_PATH to an installed Chrome
python tests/browser_check.py
python tests/status_check.py
```

The browser tests freeze the clock at 06 Dec 2026, 8 pm IST, because the fixtures are for December 2026. Screenshots go to `tests/shots/`, which git ignores.

## Privacy

The salary, bills and savings in the tests and screenshots are made-up examples. Real data lives only in the app's private storage, never in this repository.

## History

1. Dark single-page version: Overview, Spends and Plan tabs.
2. Neo-brutalist restyle of the same app.
3. Calm glow (current): dark screens for a quick look, light sheets with the detail on tap, frosted-glass buttons, dot-matrix figures, and status colours that move from green to amber to red as money gets tight.

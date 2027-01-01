# Stock Bot

[![Tests](https://github.com/Travispecoraro/stock-bot/actions/workflows/tests.yml/badge.svg)](https://github.com/Travispecoraro/stock-bot/actions/workflows/tests.yml)

Tracks stock trades disclosed by members of Congress, company insiders, activist investors and large funds. It posts new ones to Discord and charts how the tracked stocks have done against the S&P 500. It runs by itself on GitHub Actions, with no server and no cost.

![The dashboard's performance page](docs/dashboard.png)

## How it works

| Script | Job | Source |
|---|---|---|
| `monitor.py`, `congress_sources.py` | House and Senate trades, including reading the House's PDF filings | House Clerk, Senate eFD |
| `insiders.py` | Insider buys and sells (Form 4) | SEC EDGAR |
| `edgar_watch.py` | Activist stakes (13D/13G) and fund holdings (13F) | SEC EDGAR |
| `prices.py` | The performance index and its S&P 500 comparison | Yahoo Finance |
| `heartbeat.py`, `notify.py` | Daily summary and Discord messages | |
| `dashboard.html` | One-file dashboard that reads the data from this repo | GitHub API |

A scheduled workflow runs the scripts in order. There is no database: each run compares the filings with `state.json`, alerts on anything new, and commits the updated file back to the repo. `roster.yaml` sets who to follow and `config.yaml` sets the alert rules.

The workflow asks for a run every 30 minutes, but GitHub delays and skips scheduled runs, so expect a few a day. That is fine here: Congress has up to 45 days to disclose a trade.

## Limits

- **The chart is not a trading result.** Trades count from the day they happened, which is before they were public. Nobody could have earned this return by following the filings.
- Congress discloses dollar ranges, not exact amounts, so who still holds a stock is an estimate from range midpoints.
- Scanned paper filings have no readable text and are skipped.
- Yahoo's price endpoint is unofficial. If it stops working, the last good chart stays up and the run shows a warning.

## Tests

```sh
pip install -r requirements-dev.txt
pytest
```

The tests are offline: filings, prices and Discord are all stubbed. They run on every push.

## Setup (one time, ~10 minutes)

**1. Create the Discord webhook.** In your Discord server: Server Settings → Integrations → Webhooks → New Webhook. Pick the channel, copy the webhook URL.

**2. Get your Discord user ID** (optional, for @mentions). Discord Settings → Advanced → enable Developer Mode. Then right-click your own name anywhere → Copy User ID. It goes in a secret in step 4, not in `config.yaml`, so it stays private.

**3. Create a GitHub repo** (private is fine) and upload all of these files, preserving the `.github/workflows/` folder structure.

**4. Add secrets.** In the repo: Settings → Secrets and variables → Actions → New repository secret:
   - `DISCORD_WEBHOOK_URL` — the URL from step 1
   - `DISCORD_USER_ID` — the ID from step 2 (optional)
   - `SEC_USER_AGENT` — a name and contact email, which the SEC asks automated tools to send
   - `FINNHUB_API_KEY` — only if you turn on `finnhub_enrichment`

**5. Enable and test.** Go to the Actions tab, enable workflows if prompted, click "Congress Trade Monitor" → "Run workflow". The first run indexes all historical trades *silently* (so you don't get flooded with years of backfill) and posts an "initialized" message. Every run after that pings you for new trades only.

## The control panel: `config.yaml`

Everything is toggled here. Edit the file on GitHub (or locally + push) and the next run picks it up automatically — no redeploy.

| Setting | What it does |
|---|---|
| `ping_buys` / `ping_sells` | Turn buy or sell alerts on/off |
| `heartbeat` | Once-daily "I'm alive, found X trades" summary |
| `notify_on_error` | Message you if a data source breaks |
| `senate_source` / `house_source` | Toggle each chamber |
| `finnhub_enrichment` | Extra per-ticker check via Finnhub (needs `watch_tickers`) |
| `min_trade_value` | Skip small trades (uses low end of disclosed range) |
| `watch_tickers` | Empty = all stocks; or limit to a list |
| `watch_politicians` | Empty = everyone; or limit to names (partial match) |
| `lookback_days` | Ignore disclosures older than N days |
| `mention_on_trade` | Whether alerts @you |
| `heartbeat_hour_utc` | When the daily heartbeat fires (14 ≈ 9–10am ET) |
| `max_pings_per_run` | Flood protection cap per run |

## Pausing / stopping

To pause everything without deleting anything: Actions tab → Congress Trade Monitor → "⋯" menu → Disable workflow. Re-enable the same way. (Or set both `ping_buys` and `ping_sells` to `false` to keep the heartbeat running while muting trades.)

Note: GitHub automatically disables scheduled workflows in repos with no commits for 60 days. The bot's own state commits prevent this, but if you ever pause it for months you may need to re-enable it in the Actions tab.

## Costs

$0. GitHub Actions is free for public repos, and the data sources and Discord webhooks are free.

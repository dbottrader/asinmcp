# ASIN-HHC Validation Dashboard

Real-time validation dashboard over **live APIs only** — no mock data, no
simulated traffic, no random events. Polls the ledger head, checkpoint
witness, comms hub, bridge, and run-receipt index through
`GET https://asin-hhc.org/dashboard/api/status`, and lets you run a glyph
seal tamper test and an MCP `tools/list` call from the browser.

Live: https://asin-hhc.org/dashboard
API reference (real endpoints + rejected fakes): [docs/API.md](docs/API.md)

## Run it yourself (Docker)

```bash
docker compose up --build
# http://localhost:8080
```

Serves the static dashboard + docs with nginx. No secrets, no environment
variables, no backend of its own — the page calls the public
`asin-hhc.org` APIs (CORS-open aggregation endpoint), so a local copy shows
the same live numbers as the hosted one. If the network is down, the
dashboard says so instead of inventing data.

## Run without Docker

Open `index.html` in a browser, or serve the folder with any static server:

```bash
python3 -m http.server 8080
```

## Tests

```bash
python3 tests/test_dashboard.py
```

Live-endpoint shape checks + static guards (no `Math.random`, no fake
package names outside the rejected-list, no fallback secrets, tamper seal
recompute, MCP tool count matches docs).

## Honest bounds

Seal = tamper-evidence, not authentication/encryption. Hz = checksum label.
Sales 0, settled 1 (5 HHC, Base), ledger seq 802, QUEST-004 49/50.

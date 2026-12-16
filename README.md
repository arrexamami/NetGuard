# NetGuard

NetGuard is a self-hosted network and system monitoring dashboard for the computer running the application. It combines local interface counters and operating-system resource statistics with a configurable, single-endpoint internet connectivity check. The Flask API serves a responsive browser dashboard and stores settings, history, and monitoring events in SQLite.

> **Privacy scope:** system statistics and interface details are collected only from the local host. The connectivity probe contacts one configured URL; NetGuard does not scan networks, enumerate remote hosts, or send telemetry.

## Features

- Live connectivity status, endpoint response time, and last successful probe.
- Real receive/send throughput calculated from differences in local interface byte counters; the first sample is intentionally unavailable until a baseline exists.
- Packet/error/drop counters, interface details, local IP/MAC addresses, and link status.
- CPU, memory, disk, and uptime metrics collected with `psutil`.
- Rolling charts for throughput, latency, CPU, and memory, plus a clear-history action.
- SQLite-backed settings and event logs, with category filtering, text search, and newest-first sorting.
- Configurable refresh period, alert thresholds, chart retention window, and dark/light theme.
- Deduplicated in-dashboard alerts for high CPU/RAM, high latency, and connectivity loss.
- Local-first default binding (`127.0.0.1`) and bounded connectivity probe timeout.

## Screenshots

The dashboard, interface inventory, monitoring log, and settings views are served by the application. Capture screenshots from a running instance for a portfolio README; no host metrics are bundled as example images.

## Technology

- Python 3.10+
- Flask 3
- psutil
- SQLite
- HTML5, CSS3, and vanilla JavaScript
- Chart.js and Font Awesome (loaded from public CDNs)
- pytest

## Install and run

From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). NetGuard creates `instance/netguard.sqlite3` on first run. Stop the development server with `Ctrl+C`.

On Windows PowerShell, activate the environment with:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Optional environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `NETGUARD_SECRET_KEY` | Generated for this process | Flask secret key; set a stable random value for a persistent deployment. |
| `NETGUARD_DATABASE` | `instance/netguard.sqlite3` | SQLite file path. |
| `NETGUARD_CONNECTIVITY_URL` | `https://www.google.com/generate_204` | The single URL used by connectivity probes. |
| `NETGUARD_HOST` | `127.0.0.1` | Bind address. Keep loopback unless deployment access is intentionally secured. |
| `NETGUARD_PORT` | `5000` | HTTP port. |

Connectivity checks have a fixed 2.5 second timeout. The configured URL should be a trusted HTTP(S) endpoint expected to respond without authentication. Avoid exposing this development server directly to the public internet.

## API

All responses are JSON. Monitoring endpoints report data from the local host and return an error status instead of fabricated measurements when a required sample cannot be collected.

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/status` | Collect and return a current connectivity, network, system, interface, and alert snapshot; records a history sample. |
| `GET` | `/api/network` | Most recently sampled aggregate network counters and throughput. Returns `503` until sampled. |
| `GET` | `/api/interfaces` | Local network interfaces, IP addresses, status, and counters. |
| `GET` | `/api/system` | Most recently sampled CPU, memory, disk, and uptime metrics. Returns `503` until sampled. |
| `GET` | `/api/latency` | Run an individual bounded connectivity probe. |
| `GET` | `/api/history` | Stored chart samples within the configured history window. |
| `DELETE` | `/api/history` | Clear stored chart history. |
| `GET` | `/api/logs` | Newest-first logs; optional `category`, `q`, and `limit` query parameters. |
| `GET` | `/api/alerts` | Current alert notifications. Repeated alerts are suppressed until the condition clears. |
| `GET` | `/api/settings` | Read current settings. |
| `POST` | `/api/settings` | Validate and persist a partial settings object. |
| `GET` | `/health` | Basic application health response. |

Example settings request:

```bash
curl -X POST http://127.0.0.1:5000/api/settings \
  -H 'Content-Type: application/json' \
  -d '{"refresh_interval":3,"latency_threshold":150,"cpu_threshold":85,"ram_threshold":90,"history_duration":60,"theme":"dark"}'
```

Supported settings ranges: refresh interval `2–5` seconds, latency warning `10–2000` ms, CPU and RAM thresholds `1–100` percent, history duration `1–60` minutes, and theme `dark` or `light`. Unknown fields and invalid values return `400`.

## Architecture

```text
app.py                  Flask application factory and route registration
config.py               Environment-based application configuration
database/db.py          SQLite schema, settings, log, and history access
modules/
  alerts.py             In-process alert transition/deduplication
  connectivity.py       Bounded HTTP connectivity probe
  logger.py             Timestamped SQLite event writer
  monitoring.py         Local sampling orchestration and change detection
  network_monitor.py    Interface counters and local addresses (psutil)
  system_monitor.py     CPU, RAM, disk, and uptime collection (psutil)
routes/                 Dashboard and REST API blueprints
templates/              Overview, interfaces, logs, and settings pages
static/                 Responsive styling and browser-side polling/charts
tests/                  API, monitor calculations, system, and database tests
```

## Tests

```bash
source .venv/bin/activate
pytest -q
```

Tests replace the connectivity probe with a deterministic local stub; a real internet connection is not required.

## Troubleshooting

- **Port is already in use:** set `NETGUARD_PORT=5050` and restart.
- **Dashboard reports monitoring unavailable:** inspect the terminal output and verify the host permits `psutil` access. Check `/health` to distinguish application startup from sampling errors.
- **Connectivity is offline:** confirm the configured endpoint is reachable from the host and that DNS/firewall rules permit HTTPS. The probe times out after 2.5 seconds.
- **Charts show no throughput initially:** the first counter sample establishes a baseline; a measured rate appears on the next sample. A true zero is shown after a valid unchanged-counter interval.
- **Missing charts or icons:** Chart.js and Font Awesome load from CDNs; check browser access to those CDNs. The REST API and monitoring continue to work if they are unavailable.
- **Database permission errors:** ensure the process can create/write the directory containing `NETGUARD_DATABASE`.

## Future improvements

- Optional authenticated access and a production WSGI deployment profile.
- Persist alert state across process restarts and add alert acknowledgement.
- Interface selection, configurable local retention policies, and exportable reports.
- Optional endpoint TLS certificate diagnostics and pluggable probe methods.
- Automated browser-level accessibility and responsive-layout tests.

# Metrics Demo: containerized services with monitoring and alerting

![CI](https://github.com/soulofabyss/metrics-demo/actions/workflows/ci.yml/badge.svg)

A small stack of Dockerized Python services monitored with Prometheus and Grafana.
It includes provisioned dashboards, alert rules, built-in fault injection, a native
host-metrics agent, and a CI pipeline that builds and vulnerability-scans the images.
Everything starts with one command.

![API overview dashboard](docs/dashboard-healthy.png)

## What's in it

| Component | Role | Port |
|---|---|---|
| `api` | FastAPI service: `/hello`, `/health`, `/metrics`, `/windows-metrics` | 8000 |
| `client` | Calls the API every 2s, records success / error / failure and response time | 8001 (internal) |
| `prometheus` | Scrapes metrics, evaluates alert rules | 9090 |
| `grafana` | Dashboards, provisioned from files in this repo | 3000 |
| `agent` | Python script on the host that pushes Windows CPU / RAM / disk to the API | n/a |

## Architecture

```
                 GET /hello every 2s
      client ──────────────────────────▶ api ◀──── POST /windows-metrics ──── agent
        │                                 │                                (runs on the host)
        │ /metrics (:8001)                │ /metrics (:8000)
        └──────────────┐   ┌──────────────┘
                       ▼   ▼
                   Prometheus  (scrapes every 5s, evaluates alert rules)
                       ▲
                       │ PromQL queries
                    Grafana  (dashboards loaded from ./grafana)
```

Data flow for host metrics: the agent **pushes** readings to the API, which keeps them in
Prometheus gauges. Prometheus **pulls** them from the API's `/metrics` page like any other
target, and Grafana **queries** Prometheus.

## Quick start

Requirements: Docker Desktop (or Docker Engine + Compose). Python 3 is only needed for the agent.

```powershell
git clone https://github.com/soulofabyss/metrics-demo.git
cd YOUR-REPO
.\run.ps1 up
```

| URL | What |
|---|---|
| http://localhost:8000/hello | The API |
| http://localhost:9090/targets | Prometheus scrape status |
| http://localhost:9090/alerts | Alert rules and their state |
| http://localhost:3000 | Grafana (login `admin` / `admin`, local use only) |

Two dashboards load automatically: **API overview** and **Windows host**. No clicking required.

### Commands

| Windows| What it does |
|---|---|---|
| `.\run.ps1 up` | Build and start the stack |
| `.\run.ps1 status` | Show container status |
| `.\run.ps1 logs` | Follow all logs |
| `.\run.ps1 fail [rate]`  | Inject HTTP 500s (default 0.4 = 40%) |
| `.\run.ps1 slow [secs]`  | Inject latency (default 3s) |
| `.\run.ps1 heal` | Remove fault injection |
| `.\run.ps1 agent` | Run the host metrics agent (creates its own venv on first run) |
| `.\run.ps1 down` | Stop everything |
| `.\run.ps1 reset` | Stop and wipe Grafana's stored data |

## Dashboards

**API overview**: request rate (split by status code), average latency, client errors and failures.

**Windows host**: CPU / RAM / disk gauges with warning thresholds, an "agent last seen" indicator, and a history graph.

![Windows host dashboard](docs/dashboard-windows.png)

Both are plain JSON files in `grafana/dashboards/`, so changes go through Git like any other code.

## Failure scenarios

The API has two switches, set through environment variables:

| Command | What happens | What you see |
|---|---|---|
| `fail` | 40% of `/hello` calls return HTTP 500 | A `status="500"` line appears; client errors rise; `ClientRequestsFailing` fires |
| `slow 1.5` | Every request takes 1.5s | Latency jumps to about 1.5s; no failures |
| `slow 3` | Every request takes 3s, longer than the client's 2s timeout | The API still reports `200` and looks healthy, but the client times out and counts failures |
| `docker compose stop api` | API container stops | `ApiDown` fires; client failures spike |

The `slow 3` case is the interesting one: **server-side metrics look fine while users are
failing**, which is why this project watches both the API and the client.

![Dashboard during a failure](docs/dashboard-failure.png)

## Alerts

Defined in `prometheus/alerts.yml`, evaluated every 5 seconds:

| Alert | Fires when | Severity |
|---|---|---|
| `ClientRequestsFailing` | More than 0.1 failed requests per second for 30s | warning |
| `ApiDown` | Prometheus can't scrape the API for 15s | critical |
| `WindowsAgentStale` | No push from the host agent for 30s | warning |

<!-- Delete the WindowsAgentStale row if you didn't add that rule. -->

![Alert firing](docs/alert-firing.png)

Alerts are visible in Prometheus only; nothing is sent anywhere yet (see *Next steps*).

## Host metrics agent

Containers on Docker Desktop only see the hidden Linux VM, not the real host. `agent/windows_agent.py`
runs natively and reads the real machine's CPU, RAM and disk with `psutil`.

```powershell
.\run.ps1 agent                                # push to the local API
$env:API_URL="http://<other-host>:8000/windows-metrics"; .\run.ps1 agent   # push elsewhere
```

The disk to measure defaults to `C:\` on Windows.

## CI

`.github/workflows/ci.yml` runs on every push and pull request:

- **build-and-scan**: a matrix over `api` and `client`, so both build and are scanned in parallel with [Trivy](https://github.com/aquasecurity/trivy) (HIGH/CRITICAL findings).
- **validate-compose**: runs `docker compose config -q` to catch broken Compose files.

Trivy currently runs in report-only mode and results appear in the job log.

## Project structure

```
.
├── api/                  # FastAPI service + Dockerfile
├── client/               # Request loop + Dockerfile
├── agent/                # Host metrics agent (runs outside Docker)
├── prometheus/           # prometheus.yml (scrape config), alerts.yml (rules)
├── grafana/
│   ├── provisioning/     # Data source + dashboard loader
│   └── dashboards/       # Dashboard JSON files
├── docs/                 # Screenshots
├── .github/workflows/    # CI pipeline
├── docker-compose.yml
├── run.ps1               # Command wrapper (Windows)
└── run.sh                # Command wrapper (Linux / Mac)
```

## Design decisions

- **Prometheus + Grafana**: the standard open-source monitoring stack.
- **Provisioning instead of clicking**: data source and dashboards load from files, so a fresh clone gives a working dashboard (config as code).
- **Fault injection via environment variables**: behaviour changes without editing code or rebuilding images.
- **Push model for the host agent**: so it can later run outside the Docker network. The trade-off is that a gauge keeps its last value if the agent dies, which is why there's a "last push" timestamp and a staleness alert.


## Known limitations

- `/windows-metrics` has **no authentication**. Fine locally; it would need a token before being exposed.
- Grafana uses the default `admin` / `admin` login. Local use only.
- Alerts are not delivered anywhere (no Alertmanager).
- Trivy results are only visible in CI logs.
- Single instance of everything; no persistence for Prometheus data between `down -v`.

## Next steps

- Alertmanager with Slack or email notifications
- Publish Trivy results to the GitHub Security tab (SARIF) and push images to GHCR from CI
- Replace the custom agent with a pull-based exporter (`windows_exporter`)
- Deploy to a cloud VM with Terraform

## What I learned

- Why `depends_on` isn't enough and containers need health checks
- Counters vs gauges, and why `rate()` is needed to graph a counter
- A timeout is not an error response: the server can look healthy while the client fails
- Debugging by following data through each hop (agent, API, Prometheus, Grafana)
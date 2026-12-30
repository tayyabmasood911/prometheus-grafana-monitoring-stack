# Prometheus & Grafana Monitoring Stack

<p align="center">
  <img src="docs/images/architecture-white.jpg" alt="Prometheus and Grafana Monitoring Architecture" width="100%" />
</p>

A Docker Compose observability stack combining Prometheus, Grafana (with auto-provisioned datasource and host overview dashboard), Alertmanager, `node-exporter`, and `cAdvisor`, plus a Kubernetes `kube-prometheus-stack` Helm values file (`k8s/kube-prometheus-values.yaml`).

## Status & Verification Scope

- **Included & validated offline:** `docker compose config --quiet`, YAML/JSON parsing, and `tests/test_validation.py` confirm every Prometheus scrape target matches a defined Compose service, Alertmanager and alert rules are wired, and Grafana provisioning references match the dashboard JSON. GitHub Actions CI additionally runs `promtool check config` and `promtool check rules` via `prom/prometheus:v2.55.1`.
- **Not live-deployed:** This stack was **not** started against live containers or a Kubernetes cluster during validation in this workspace. Replace placeholder credentials and Slack webhook URLs before running in shared or production environments.

## Repository Structure

```text
.
|-- docker-compose.yml                          # prometheus, alertmanager, grafana, node-exporter, cadvisor
|-- prometheus.yml                              # Scrape jobs matching Compose services + alertmanager target
|-- alert.rules.yml                             # InstanceDown, HighCPUUsage, HighMemoryUsage, DiskSpaceLow, ContainerRestarting
|-- alertmanager.yml                            # Routing tree + placeholder Slack webhook config
|-- grafana/
|   |-- provisioning/
|   |   |-- datasources/prometheus.yml          # Auto-provisioned Prometheus datasource (uid: prometheus)
|   |   `-- dashboards/dashboards.yml           # File dashboard provider
|   `-- dashboards/host-overview.json           # Targets up, CPU, memory, disk, network panels
|-- k8s/kube-prometheus-values.yaml             # Helm values for prometheus-community/kube-prometheus-stack
|-- config/production.env.example
|-- docs/images/
|-- tests/test_validation.py
|-- .github/workflows/ci.yml
`-- Makefile
```

## Quick Start (Docker Compose)

### Prerequisites

- Docker Engine with Docker Compose v2+
- Python 3.10+ with `pyyaml` and `pytest` (for local tests)

### Configuration Notes

- **Grafana credentials:** `docker-compose.yml` uses `${GRAFANA_ADMIN_USER:-admin}` and `${GRAFANA_ADMIN_PASSWORD:-admin}` as **local demo defaults**. Override them via `.env` or environment variables before exposing Grafana.
- **Alertmanager Slack webhook:** `alertmanager.yml` contains a placeholder URL (`https://hooks.slack.com/services/REPLACE_WITH/SLACK_WEBHOOK_URL`) and no real secret. Substitute `${SLACK_WEBHOOK_URL}` (e.g., via `envsubst`) or switch to `api_url_file: /run/secrets/slack_webhook_url` before enabling Slack notifications.
- **Note on `cAdvisor` / `node-exporter`:** Host filesystem mounts (`/proc`, `/sys`, `/var/lib/docker`) are designed for Linux Docker hosts. On Docker Desktop (Windows/macOS), container/host metrics reflect the Linux VM.

### Run & Validate

```bash
# Validate Compose config, YAML/JSON, and Prometheus config/rules
make validate

# Run pytest validation checks
make test

# Start the stack
make up

# Follow logs / stop
make logs
make down
```

Default local endpoints when running:
- Prometheus: `http://localhost:9090`
- Alertmanager: `http://localhost:9093`
- Grafana: `http://localhost:3000`

## Kubernetes Deployment Option

A values file for `prometheus-community/kube-prometheus-stack` is included at `k8s/kube-prometheus-values.yaml`:

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace \
  -f k8s/kube-prometheus-values.yaml
```

## License

This project is licensed under the [MIT License](LICENSE).

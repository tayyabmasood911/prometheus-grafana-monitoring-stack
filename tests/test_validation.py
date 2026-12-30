import json
from pathlib import Path
import shutil
import subprocess
import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def test_fake_healthcheck_removed():
    assert not (ROOT / "scripts" / "healthcheck.sh").exists()


def test_all_yaml_and_json_parse():
    yaml_files = [p for p in ROOT.rglob("*.y*ml") if ".git" not in p.parts]
    json_files = [p for p in ROOT.rglob("*.json") if ".git" not in p.parts]
    assert yaml_files, "Expected YAML files in repository"
    assert json_files, "Expected JSON dashboard files in repository"

    for path in yaml_files:
        doc = load_yaml(path)
        assert doc is not None, f"Empty YAML file: {path}"
    for path in json_files:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        assert isinstance(data, dict), f"Invalid JSON object in {path}"


def test_compose_services_and_scrape_targets_match():
    compose = load_yaml(ROOT / "docker-compose.yml")
    prom = load_yaml(ROOT / "prometheus.yml")

    services = compose["services"]
    expected_services = {"prometheus", "grafana", "alertmanager", "node-exporter", "cadvisor"}
    assert expected_services.issubset(services.keys())

    # Every service must have a healthcheck and attach to the internal bridge network
    for name in expected_services:
        svc = services[name]
        assert "healthcheck" in svc, f"Missing healthcheck on {name}"
        assert "monitoring" in svc.get("networks", []), f"{name} must join monitoring network"

    # Every Prometheus scrape target host must match a service in docker-compose.yml
    for job in prom["scrape_configs"]:
        for static_cfg in job["static_configs"]:
            for target in static_cfg["targets"]:
                host = target.split(":")[0]
                assert host in services, (
                    f"Scrape target '{target}' in job '{job['job_name']}' does not match any Compose service"
                )

    # Alerting must point to the alertmanager service
    am_targets = []
    for am in prom["alerting"]["alertmanagers"]:
        for sc in am["static_configs"]:
            am_targets.extend(sc["targets"])
    assert any(t.startswith("alertmanager:") for t in am_targets), "Prometheus must target alertmanager service"
    assert "/etc/prometheus/alert.rules.yml" in prom["rule_files"]


def test_alert_rules_defined():
    rules_doc = load_yaml(ROOT / "alert.rules.yml")
    alert_names = {
        rule["alert"]
        for group in rules_doc["groups"]
        for rule in group["rules"]
        if "alert" in rule
    }
    expected = {
        "InstanceDown",
        "HighCPUUsage",
        "HighMemoryUsage",
        "DiskSpaceLow",
        "ContainerRestarting",
    }
    assert expected.issubset(alert_names), f"Missing alert rules: {expected - alert_names}"


def test_alertmanager_routing_and_placeholder_webhook():
    am = load_yaml(ROOT / "alertmanager.yml")
    assert am["route"]["receiver"]
    receivers = {r["name"]: r for r in am["receivers"]}
    assert am["route"]["receiver"] in receivers
    for route in am["route"].get("routes", []):
        assert route["receiver"] in receivers


def test_grafana_provisioning_and_dashboard():
    ds_path = ROOT / "grafana" / "provisioning" / "datasources" / "prometheus.yml"
    db_prov_path = ROOT / "grafana" / "provisioning" / "dashboards" / "dashboards.yml"
    dashboard_path = ROOT / "grafana" / "dashboards" / "host-overview.json"

    ds = load_yaml(ds_path)
    assert ds["datasources"][0]["url"] == "http://prometheus:9090"
    assert ds["datasources"][0]["isDefault"] is True
    ds_uid = ds["datasources"][0]["uid"]

    db_prov = load_yaml(db_prov_path)
    assert db_prov["providers"][0]["options"]["path"] == "/var/lib/grafana/dashboards"

    with dashboard_path.open("r", encoding="utf-8") as fh:
        dashboard = json.load(fh)
    assert dashboard["title"]
    assert len(dashboard["panels"]) >= 5
    for panel in dashboard["panels"]:
        assert panel["datasource"]["uid"] == ds_uid
        assert panel["targets"], f"Panel '{panel['title']}' has no queries"


def test_k8s_kube_prometheus_values_exists():
    values = load_yaml(ROOT / "k8s" / "kube-prometheus-values.yaml")
    assert values["prometheus"]["enabled"] is True
    assert values["alertmanager"]["enabled"] is True
    assert values["grafana"]["enabled"] is True


def test_docker_compose_config_valid():
    docker = shutil.which("docker")
    if docker is None:
        return
    result = subprocess.run(
        [docker, "compose", "config", "--quiet"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"docker compose config failed: {result.stderr}"

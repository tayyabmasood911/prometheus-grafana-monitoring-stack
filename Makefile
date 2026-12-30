.PHONY: help up down validate test logs

PYTHON ?= python3

help:
	@echo "Available targets:"
	@echo "  make up        - Start monitoring stack in background"
	@echo "  make down      - Stop monitoring stack"
	@echo "  make validate  - Validate Compose config, YAML/JSON syntax, and Prometheus config/rules"
	@echo "  make test      - Run pytest validation suite"
	@echo "  make logs      - Tail logs from all monitoring services"

up:
	docker compose up -d

down:
	docker compose down

validate:
	docker compose config --quiet
	$(PYTHON) -c "import json, pathlib, yaml; [yaml.safe_load(p.read_text(encoding='utf-8')) for p in pathlib.Path('.').rglob('*.y*ml') if '.git' not in p.parts]; [json.loads(p.read_text(encoding='utf-8')) for p in pathlib.Path('.').rglob('*.json') if '.git' not in p.parts]"
	docker run --rm --entrypoint promtool -v "$(PWD)/prometheus.yml:/etc/prometheus/prometheus.yml:ro" -v "$(PWD)/alert.rules.yml:/etc/prometheus/alert.rules.yml:ro" prom/prometheus:v2.55.1 check config /etc/prometheus/prometheus.yml
	docker run --rm --entrypoint promtool -v "$(PWD)/alert.rules.yml:/etc/prometheus/alert.rules.yml:ro" prom/prometheus:v2.55.1 check rules /etc/prometheus/alert.rules.yml

test:
	$(PYTHON) -m pytest -v

logs:
	docker compose logs -f

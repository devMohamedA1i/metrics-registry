# sys-metrics-registry

Zero-dependency Prometheus-format counter, gauge, and histogram registry with label support and a text exporter. A Python package for systems utilities, schedulers, and process management that runs locally, with a test suite designed to pass completely offline.

## Problem

Metrics need a scrapeable standard without heavy clients. This registry renders Prometheus exposition format directly: HELP/TYPE headers, labeled series, histogram buckets/sum/count.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Render demo metrics:

```bash
sys-metrics-registry --json
```

3. Python API:

```bash
python3 -c "from sys_metrics_registry import Registry; r=Registry(); r.counter('hits').inc(3); print(r.render())"
```

## Architecture

Counters only increase; gauges inc/dec/set; histograms accumulate bucket counts plus sum/count with `+Inf`. Series key by sorted label tuples; rendering sorts metrics for stable output.

## Usage

```python
from sys_metrics_registry import Registry

registry = Registry()
registry.counter("requests_total", "Total requests").inc()
print(registry.render())
```

CLI flags: `--json`.

## License

Apache-2.0. See [LICENSE](LICENSE).

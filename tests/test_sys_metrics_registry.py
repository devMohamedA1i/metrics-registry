import json

from sys_metrics_registry import Registry
from sys_metrics_registry.cli import main


def test_counter_gauge_histogram_render():
    registry = Registry()
    counter = registry.counter("jobs_total", "Jobs", ["kind"])
    counter.inc(2, labels={"kind": "email"})
    gauge = registry.gauge("queue_depth")
    gauge.set(5)
    gauge.dec(2)
    assert gauge.value() == 3.0
    hist = registry.histogram("latency", buckets=[0.1, 0.5, 1.0])
    hist.observe(0.05)
    hist.observe(0.7)
    text = registry.render()
    assert "# TYPE jobs_total counter" in text
    assert 'jobs_total{kind="email"} 2.0' in text
    assert 'latency_bucket{le="+Inf"} 2' in text
    assert "latency_count 2" in text


def test_cli(capsys):
    assert main(["--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["counter_mentions"] >= 1

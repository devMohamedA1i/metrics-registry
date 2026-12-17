"""CLI for sys-metrics-registry."""

from __future__ import annotations

import argparse
import json

from . import __version__
from .core import Registry


def build_parser():
    p = argparse.ArgumentParser(prog="sys-metrics-registry", description="Prometheus demo.")
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    registry = Registry()
    requests = registry.counter("http_requests_total", "Total requests", ["method"])
    requests.inc(1, labels={"method": "GET"})
    requests.inc(2, labels={"method": "GET"})
    gauge = registry.gauge("in_flight", "In flight")
    gauge.set(3)
    hist = registry.histogram("request_seconds", "Latency")
    hist.observe(0.2)
    hist.observe(1.5)
    text = registry.render()
    count = text.count("http_requests_total")
    print(
        json.dumps({"rendered_lines": len(text.splitlines()), "counter_mentions": count}, indent=2)
        if args.json
        else text
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

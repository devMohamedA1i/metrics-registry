"""Zero-dependency Prometheus-format counter/gauge/histogram registry."""

from __future__ import annotations

import threading
import time


def _escape(value):
    return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def _labels_key(labels):
    if not labels:
        return ""
    inner = ",".join(f'{k}="{_escape(labels[k])}"' for k in sorted(labels))
    return "{" + inner + "}"


class _Metric:
    kind = "gauge"

    def __init__(self, name, help_text="", labels=None):
        self.name = name
        self.help = help_text
        self.label_names = list(labels or [])
        self._series = {}
        self._lock = threading.Lock()

    def _key(self, labels):
        return tuple(sorted((labels or {}).items()))

    def _series_for(self, labels):
        key = self._key(labels)
        if key not in self._series:
            self._series[key] = self._new_series()
        return self._series[key]

    def _new_series(self):
        return 0.0


class Counter(_Metric):
    kind = "counter"

    def inc(self, amount=1.0, labels=None):
        with self._lock:
            self._series_for(labels)
            self._series[self._key(labels)] += float(amount)

    def value(self, labels=None):
        with self._lock:
            return float(self._series.get(self._key(labels), 0.0))


class Gauge(_Metric):
    kind = "gauge"

    def set(self, value, labels=None):
        with self._lock:
            self._series[self._key(labels)] = float(value)

    def inc(self, amount=1.0, labels=None):
        with self._lock:
            self._series_for(labels)
            self._series[self._key(labels)] += float(amount)

    def dec(self, amount=1.0, labels=None):
        self.inc(-float(amount), labels=labels)

    def value(self, labels=None):
        with self._lock:
            return float(self._series.get(self._key(labels), 0.0))


class Histogram(_Metric):
    kind = "histogram"

    def __init__(self, name, help_text="", labels=None, buckets=None):
        super().__init__(name, help_text, labels)
        self.buckets = sorted(buckets or [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10])

    def _new_series(self):
        return {"buckets": [0] * len(self.buckets), "sum": 0.0, "count": 0}

    def observe(self, value, labels=None):
        value = float(value)
        with self._lock:
            series = self._series_for(labels)
            for i, bound in enumerate(self.buckets):
                if value <= bound:
                    series["buckets"][i] += 1
            series["sum"] += value
            series["count"] += 1

    def snapshot(self, labels=None):
        with self._lock:
            series = self._series.get(self._key(labels))
            if series is None:
                return {"buckets": [0] * len(self.buckets), "sum": 0.0, "count": 0}
            return dict(series)


class Registry:
    def __init__(self):
        self._metrics = {}
        self._lock = threading.Lock()

    def counter(self, name, help_text="", labels=None):
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = Counter(name, help_text, labels)
            return self._metrics[name]

    def gauge(self, name, help_text="", labels=None):
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = Gauge(name, help_text, labels)
            return self._metrics[name]

    def histogram(self, name, help_text="", labels=None, buckets=None):
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = Histogram(name, help_text, labels, buckets)
            return self._metrics[name]

    def render(self):
        lines = []
        started = time.time()
        for name in sorted(self._metrics):
            metric = self._metrics[name]
            if metric.help:
                lines.append(f"# HELP {name} {metric.help}")
            lines.append(f"# TYPE {name} {metric.kind}")
            if metric.kind == "histogram":
                for key in sorted(metric._series):
                    labels = dict(key)
                    series = metric._series[key]
                    for bound, count in zip(metric.buckets, series["buckets"], strict=True):
                        lab = {**labels, "le": str(bound)}
                        lines.append(f"{name}_bucket{_labels_key(lab)} {count}")
                    lab_inf = {**labels, "le": "+Inf"}
                    lines.append(f"{name}_bucket{_labels_key(lab_inf)} {series['count']}")
                    lines.append(f"{name}_sum{_labels_key(labels)} {series['sum']}")
                    lines.append(f"{name}_count{_labels_key(labels)} {series['count']}")
            else:
                for key in sorted(metric._series):
                    lines.append(f"{name}{_labels_key(dict(key))} {metric._series[key]}")
        lines.append(f"# process start {started}")
        return "\n".join(lines) + "\n"


def timer(histogram, labels=None):
    start = time.time()

    def stop():
        histogram.observe(time.time() - start, labels=labels)

    return stop

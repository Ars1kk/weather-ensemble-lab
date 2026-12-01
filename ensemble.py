"""Compare two- and three-source temperature ensemble probabilities."""

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path


BASE_MODELS = ("gfs", "ecmwf")
MODELS = (*BASE_MODELS, "icon")
NOISE_C = {1: 1.0, 2: 1.25}
DISAGREEMENT_WEIGHT = 0.5


@dataclass(frozen=True)
class Bucket:
    label: str
    low: int | None
    high: int | None
    unit: str

    def probability(self, members, sigma):
        def cdf(value, mean):
            return .5*math.erfc((mean-value)/(sigma*math.sqrt(2)))

        probabilities = [
            (1 if self.high is None else cdf(self.high+.5, mean)) -
            (0 if self.low is None else cdf(self.low-.5, mean))
            for mean in members
        ]
        return sum(probabilities)/len(probabilities)


def distribution(bucket, forecasts, horizon):
    if horizon not in (1, 2) or any(
            len(members) < 20 or not all(map(math.isfinite, members))
            for members in forecasts.values()):
        raise ValueError("Incomplete V3 forecast or unsupported horizon")
    means = [sum(members) / len(members) for members in forecasts.values()]
    scale = 1.8 if bucket.unit == "F" else 1.0
    noise = NOISE_C[horizon] * scale
    sigma = math.hypot(noise, DISAGREEMENT_WEIGHT * (max(means) - min(means)))
    return {model: bucket.probability(members, sigma) for model, members in forecasts.items()}


def forecast_ranges(payload):
    forecasts = payload["forecasts"]
    unit = payload["unit"]
    horizon = payload["horizon_days"]
    if set(forecasts) != set(MODELS):
        raise ValueError("Provide gfs, ecmwf, and icon ensembles")
    if unit not in ("C", "F"):
        raise ValueError("Unit must be C or F")
    if not payload["ranges"]:
        raise ValueError("Provide at least one temperature range")

    rows = []
    baseline = {model: forecasts[model] for model in BASE_MODELS}
    for label, bounds in payload["ranges"].items():
        bucket = Bucket(label, bounds["low"], bounds["high"], unit)
        if any(value is not None and type(value) is not int for value in (bucket.low, bucket.high)):
            raise ValueError(f"{label}: use integer bounds or null")
        if bucket.low is not None and bucket.high is not None and bucket.low > bucket.high:
            raise ValueError(f"{label}: low exceeds high")
        combined = distribution(bucket, forecasts, horizon)
        control = distribution(bucket, baseline, horizon)
        rows.append({
            "range": label,
            "baseline": sum(control.values()) / len(control),
            "blend": sum(combined.values()) / len(combined),
            "sources": combined,
        })
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forecast_file", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.forecast_file.read_text(encoding="utf-8"))
        print(json.dumps(forecast_ranges(data), indent=2))
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

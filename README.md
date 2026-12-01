# Weather Ensemble Lab

This project estimates the probability of rounded daily high temperatures falling in a set of ranges. It compares an equal-weight blend of GFS and ECMWF ensemble forecasts with a blend that also includes ICON.

The model smooths each member with a Gaussian distribution, then gives each source the same weight even when ensemble sizes differ. The smoothing increases when the source means are further apart.

## Run the example

```sh
python ensemble.py examples/forecast.json
```

The sample uses invented Celsius forecasts for a one-day horizon. The output shows each model's probability, the two-model baseline, and the three-model blend for every range.

The JSON input accepts `horizon_days` of 1 or 2, a `unit` of `C` or `F`, and at least 20 finite values per source. Set `low` or `high` to `null` for an open-ended range. Entire-degree bounds are inclusive. The smoothing settings are assumptions from the original experiment. Evaluating their accuracy would require archived forecasts and matching observations.

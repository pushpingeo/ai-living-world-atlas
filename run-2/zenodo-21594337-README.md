# Global mobile-coverage maps with uncertainty, 1999-2030

1 km resolution mobile-network coverage estimates for 2G, 3G and 4G across
214 countries, 1999-2030, with a calibrated 90% uncertainty interval.
Version 1 · built 2026-08-26.

## Quick start

The rasters ship as one ZIP per UN M49 subregion, so fetch only the regions
you need. `regions.csv` maps each country to its archive. Archives range from
25 MB (Micronesia) to 31 GB (Eastern Europe, which contains Russia); the
median country sits in a 4.2 GB archive. Unzipping preserves the
`<layer>/<technology>/` structure.

```bash
unzip northern_america.zip   # -> combined/ ml/ structural/ vision/
```
```python
import rasterio
with rasterio.open('combined/4G/USA_4G_2025_v1.tif') as src:
    mean  = src.read(1)   # BMA posterior mean coverage probability
    lower = src.read(2)   # conformal 5% lower bound
    upper = src.read(3)   # conformal 95% upper bound
```

## Archives
`{subregion}.zip`, one per UN M49 subregion (22 in total), each holding the
full 1999-2030 series for every country in that subregion, for every layer and
technology. `regions.csv` maps ISO3 to its archive; `manifest.csv` gives the
size, file count, member countries and SHA-256 of each.

Inside an archive:
- `combined/` — Bayesian-model-averaged best estimate + conformal 90% interval
  (3-band). **Recommended for general use.**
- `ml/`, `structural/`, `vision/` — the individual Track A / B / C means (1-band).

## Files
- `regions.csv` — per country: its UN M49 subregion and the archive holding
  it. This is the lookup to use when you want one country and need to know
  which ZIP to fetch.
- `index.csv` — per (country, technology): each track's held-out Brier
  score, its BMA weight, and the single recommended track.
- `reliable_coverages.csv` — ground-truth reliable labels (verifiable).
- `reliable_legacy_report.csv` — legacy-filter PASS/FAIL outcomes per check
  (value columns withheld).
- `launch_year_certification.csv` — per (country, technology) the certified
  first year of commercial availability, with its evidence tier.
- `launch_year_provenance.csv` — one row per (cell, source) behind those years,
  with publication, URL and the quoted phrase the year rests on.
- `population_total_correction.csv` — countries whose 2021-2030 population
  totals were taken from the raster rather than a sampled column.
- `supplementary.zip` — `sensitivity/` (label-filter perturbation sweeps) and
  `config_snapshot/` (configuration record: `resolved_settings.json` holds the
  settings read back out of the shipped artifacts and is authoritative; the
  YAML files are repository templates that the release overrode in places,
  as its README explains).
- `metadata.yaml`, `CITATION.cff` — machine-readable metadata + citation.

## License
CC-BY-4.0 (with source attribution per the GSMA MCE terms; released
rasters are model output — observed MCE values are never redistributed).

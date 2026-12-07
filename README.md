# IND-03 Effluent Cooling Rates in WasteWater Treatment

**Topic ID:** `[IND-03 Effluent Cooling Rates under Pillar 5: Industrial Process and Waste]` · **Course:** Computer Programming 1 · TUP Manila · **Final Project Title:** Automated Temperature Trend Analysis and Statistical Modelling of Effluent Cooling Rates in Wastewater Treatment UsingPython-Based Data Pipelines **Student ID:** TUPM-26-3615


A Flask application (extended from Laboratory Activity 10) with Register / Login pages and a login-protected research dashboard: cleaned-data summaries, descriptive statistics, static graphs and playable animations.

---

## Dataset

| Item | Value |
|---|---|
| Source | U.S. Geological Survey (USGS) Water Data for the Nation — https://waterdata.usgs.gov/ (export bundle `2026-12-05T04-41-00.547Z-download.zip`) |
| License | U.S. Government Works / USGS public domain (attribution to USGS requested). All CSVs are below GitHub's 100 MB limit (`daily.csv` ≈ 3.48 MB). |
| Variables | `monitoring_location_id`, `parameter_code`, `statistic_id`, `time`, `value` (daily water temperature, degC), `approval_status`, `unit_of_measure`, `measurement_time`, `measurement_type`, `channel_flow` (ft^3/s), `channel_area` (ft^2), `channel_width` (ft), `channel_velocity` (ft/s), `drainage_area` (sq mi), `altitude` (ft), `x` (longitude), `y` (latitude) |
| Unique filter | `county_name == "Ontario County"` (New York, state FIPS 36, county FIPS 069) across approved daily water temperature series, channel discharge measurements and monitoring stations |

**Files in `data/`:**

| File | Rows | Contents |
|---|---|---|
| `2026-12-05T04-41-00.547Z-daily.csv` | 16,215 | Daily water temperature series |
| `2026-12-05T04-41-00.547Z-channel-measurements.csv` | 2,045 | Channel discharge measurements |
| `2026-12-05T04-41-00.547Z-monitoring-locations.csv` | 1,316 | Station names, site types, coordinates, drainage area, altitude |
| `2026-12-05T04-41-00.547Z-combined-metadata.csv` and `...-time-series-metadata.csv` | — | Station and time-series parameter metadata |

**To reproduce the raw files:** open USGS Water Data for the Nation, filter by State = New York and County = Ontario County, then export Daily Data, Channel Measurements, Monitoring Locations and Metadata as CSV into `data/`.

---

## Retained from Activity 10 → new features

- **Retained:** Flask + Jinja2 templates, Flask-WTF validated forms, Flask-SQLAlchemy (SQLite) `User` model with `werkzeug.security` password hashing, Flask-Login sessions (`@login_required`), shared `base.html`, `login.html`, `register.html`, custom CSS/JS.
- **New:** modular `analysis/` pipeline (`cleaning.py`, `pipeline.py`, `stats.py`), visualization and animation engine (`viz.py`), and a protected dashboard (`app.py`, `templates/dashboard.html`) serving tables, static figures and animations.

---

## Setup (Windows PowerShell)

```powershell
git clone <YOUR_GITHUB_REPO_URL>
cd Finals_Comprog
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS / Linux: `python3 -m venv venv` then `source venv/bin/activate`.

1. **Data:** place the USGS CSV files inside `data/` (see Dataset).
2. **Secret key:** set `SECRET_KEY` in your environment (or a local `.env` excluded from Git), e.g. `$env:SECRET_KEY="replace-with-a-strong-random-secret-key"` (macOS / Linux: `export SECRET_KEY="..."`).
3. **Database:** the empty SQLite account database (`instance/app.db` or `app.db`) is created automatically on first launch and is not tracked by Git. No accounts are included. To create it manually:
   ```powershell
   python -c "from app import app, db; app.app_context().push(); db.create_all(); print('Database initialized.')"
   ```

---

## Run

```powershell
python app.py
```

Open http://127.0.0.1:5000/

---

## Use

1. **Register** (unique username, valid email, password) → **Log in** → the protected dashboard opens.
2. **Regenerate the analysis** from the raw CSVs when needed:
   ```powershell
   python analysis/pipeline.py
   python analysis/stats.py
   python analysis/viz.py
   ```
3. **Static graphs** (`outputs/static/`) are shown on the dashboard and research views, or individually at `/outputs/static/<filename>` when logged in.
4. **Animations** (`outputs/animations/`) are interactive Plotly HTML: use **Play / Pause** and the timeline slider under each chart, and hover over points to read exact values.

---

## Project layout

```
app.py  models.py  forms.py
analysis/   cleaning.py  pipeline.py  stats.py  viz.py
templates/  base, login, register, dashboard
static/     css/js assets
data/       USGS CSV files (you add them)
outputs/    tables/ (CSV)  static/ (PNG)  animations/ (HTML)  - served only through login-protected routes
```

Generated tables: `cleaning_summary.csv` (duplicate/missing-value audit), `descriptive_stats.csv` (count, mean, median, std, variance, min, max, range, Q1, Q3, IQR), `daily_summary.csv`, `channel_measurements_summary.csv`, `monitoring_locations_summary.csv`.

---

## Reproducibility notes

- Re-run `pipeline.py` → `stats.py` → `viz.py` in that order to rebuild every table and figure from `data/`.
- Run `pip freeze > requirements.txt` after testing in your own environment to record the exact versions you demonstrate.

---

## Known limitations

- `drainage_area` is filled mainly for surface-water sites (61 of 1,316 locations) and is empty for groundwater wells; this follows USGS reporting conventions and is not data loss.
- All results are limited to Ontario County, NY (FIPS 36-069) and should not be generalized statewide without widening the USGS query.
- Accounts are stored in a local SQLite file meant for single-machine evaluation, not concurrent multi-server production use.
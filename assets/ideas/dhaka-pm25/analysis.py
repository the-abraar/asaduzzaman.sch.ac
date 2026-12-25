# /// script
# requires-python = ">=3.11"
# dependencies = ["openpyxl==3.1.5"]
# ///
"""CAMS model PM2.5 against Dhaka monitors. Method: plan.md. Run: uv run analysis.py

Downloads go to data/ once; reruns use those copies. Writes results.json and figure.svg.
"""
import csv, datetime as dt, gzip, hashlib, io, json, math, random, re, statistics, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
S3 = "https://openaq-data-archive.s3.amazonaws.com/"
PREFIX = "records/csv.gz/locationid=8415/"
MODEL_URL = ("https://air-quality-api.open-meteo.com/v1/air-quality?latitude=23.796373&longitude=90.424614"
             "&hourly=pm2_5&start_date=2022-08-01&end_date=2025-03-31&timezone=Asia%2FDhaka&domains=cams_global")
DOE_URL = ("https://data.mendeley.com/public-files/datasets/hwmzyh5w4w/files/"
           "ab4e3839-ae55-43d0-beb7-a65672cd9297/file_downloaded")
DOE_SHA = "d9bec4d0d6dd7696f6f6b4c95ee03eaa04139b55481a1db6267d153991e04ecc"
H = dt.timedelta(hours=1)
D = dt.date
START = D(2022, 8, 1)
FIT = (D(2023, 11, 1), D(2024, 3, 31))
TEST = (D(2024, 11, 12), D(2025, 3, 24))
PERIODS = {
    "dry_2022_23_old_cycle": (D(2022, 11, 1), D(2023, 3, 31)),
    "apr_oct_2023": (D(2023, 4, 1), D(2023, 10, 31)),
    "dry_2023_24_fit": FIT,
    "apr_oct_2024": (D(2024, 4, 1), D(2024, 10, 31)),
    "post_upgrade_test": TEST,
}


# ---- fetching -------------------------------------------------------------
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "research-script"})
    for attempt in range(5):  # S3 connections sometimes stall
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except OSError:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def saved(name, url, build):
    """Return data/<name>, building it only when absent; record url, date and checksum."""
    path, log = DATA / name, DATA / "sources.json"
    meta = json.loads(log.read_text()) if log.exists() else {}
    if not path.exists():
        DATA.mkdir(exist_ok=True)
        tmp = path.with_suffix(".part")
        tmp.write_bytes(build())
        tmp.rename(path)
        meta.pop(name, None)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if name not in meta:
        meta[name] = {"url": url, "accessed": D.today().isoformat(), "sha256": sha}
        log.write_text(json.dumps(meta, indent=1))
    assert meta[name]["sha256"] == sha, f"{name} changed since it was saved"
    return path


def build_openaq():
    keys = []
    for year in range(2022, 2026):
        xml = get(f"{S3}?list-type=2&prefix={PREFIX}year={year}/").decode()
        assert "<IsTruncated>false" in xml, "listing truncated"
        keys += re.findall(r"<Key>([^<]+)</Key>", xml)
    keys = sorted(k for k in keys if k.rsplit("-", 1)[1][:8] >= "20220801")
    with ThreadPoolExecutor(16) as pool:
        blobs = list(pool.map(lambda k: get(S3 + k.replace("=", "%3D")), keys))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:  # members are the original .csv.gz files
        for k, b in zip(keys, blobs):
            z.writestr(k, b)
    return buf.getvalue()


# ---- loading --------------------------------------------------------------
def clean(rows):
    """rows: (hour-ending stamp, raw value). Apply the plan's drop rules and count them."""
    out, c = {}, {"read": 0, "used": 0, "missing": 0, "below_0": 0, "above_1000": 0, "duplicate_stamp": 0}
    for t, v in rows:
        c["read"] += 1
        try:
            v = float(v)
        except (TypeError, ValueError):
            c["missing"] += 1
            continue
        if math.isnan(v):
            c["missing"] += 1
        elif v < 0:
            c["below_0"] += 1
        elif v > 1000:
            c["above_1000"] += 1
        elif t in out:
            c["duplicate_stamp"] += 1
        else:
            out[t] = v
    c["used"] = len(out)
    return out, c


def load_embassy():
    path = saved("openaq_8415.zip", S3 + "?list-type=2&prefix=" + PREFIX, build_openaq)
    rows, other = [], 0
    with zipfile.ZipFile(path) as z:
        files = len(z.namelist())
        for name in sorted(z.namelist()):
            for r in csv.DictReader(io.StringIO(gzip.decompress(z.read(name)).decode("utf-8"))):
                if r["parameter"] != "pm25":  # the files also carry ozone
                    other += 1
                    continue
                assert r["datetime"].endswith("+06:00") and r["units"] == "µg/m³"
                rows.append((dt.datetime.fromisoformat(r["datetime"][:19]), r["value"]))
    out, c = clean(rows)
    c["files"], c["non_pm25_rows_skipped"] = files, other
    c["first_stamp"], c["last_stamp"] = min(out).isoformat(), max(out).isoformat()
    return out, c


def load_model():
    j = json.loads(saved("openmeteo_cams_global.json", MODEL_URL, lambda: get(MODEL_URL)).read_text())
    assert j["utc_offset_seconds"] == 21600
    h = j["hourly"]
    out = {dt.datetime.fromisoformat(t): v for t, v in zip(h["time"], h["pm2_5"]) if v is not None}
    return out, {"read": len(h["time"]), "used": len(out), "missing": len(h["time"]) - len(out),
                 "grid_lat": j["latitude"], "grid_lon": j["longitude"]}


def load_doe():
    import openpyxl
    path = saved("CAMS-BD.zip", DOE_URL, lambda: get(DOE_URL))
    assert hashlib.sha256(path.read_bytes()).hexdigest() == DOE_SHA
    rows = []
    with zipfile.ZipFile(path) as z:
        for year in (2022, 2023, 2024):
            name = next(n for n in z.namelist() if n.endswith(f"_{year}.xlsx"))
            sheet = openpyxl.load_workbook(io.BytesIO(z.read(name)), read_only=True).worksheets[0]
            it = sheet.iter_rows(values_only=True)
            col = list(next(it)).index("PM2.5")  # column order differs between years
            for r in it:
                # rows without a date are unit headers and per-station min/max lines
                if str(r[0]).strip() == "Darussalam" and isinstance(r[1], dt.datetime):
                    t = (r[1] + dt.timedelta(seconds=30)).replace(second=0, microsecond=0)
                    if t.date() >= START:
                        rows.append((t, r[col]))
    out, c = clean(rows)
    c["first_stamp"], c["last_stamp"] = min(out).isoformat(), max(out).isoformat()
    return out, c


# ---- statistics -----------------------------------------------------------
def daily(obs, model, shift=0):
    """Paired-hour daily means: {day: (obs, model, n_hours)} for days with 18+ pairs.
    Stamp t is hour-ending, so it belongs to the day of t-1h; model is read at t+shift."""
    days = {}
    for t, v in obs.items():
        m = model.get(t + shift * H)
        if m is not None:
            days.setdefault((t - H).date(), []).append((v, m))
    return {d: (statistics.fmean(a for a, _ in p), statistics.fmean(b for _, b in p), len(p))
            for d, p in sorted(days.items()) if len(p) >= 18}


def window(days, span):
    return {d: x for d, x in days.items() if span[0] <= d <= span[1]}


def ape(pred, obs):
    return 100 * abs(pred - obs) / obs


def ratio_of(days):
    return statistics.median(o / m for o, m, _ in days.values())


def describe(days):
    if not days:
        return {"days": 0}
    o, m = [x[0] for x in days.values()], [x[1] for x in days.values()]
    return {"days": len(days), "monitor_mean": statistics.fmean(o), "model_mean": statistics.fmean(m),
            "median_ratio_monitor_over_model": ratio_of(days),
            "raw_model_mdape": statistics.median(ape(b, a) for a, b, _ in days.values())}


def block_ci(a, b, block=7, draws=10000, seed=1):
    """95% interval of median(a)-median(b), paired circular block bootstrap."""
    rng, n, diffs = random.Random(seed), len(a), []
    for _ in range(draws):
        idx = [(s + k) % n for s in (rng.randrange(n) for _ in range(math.ceil(n / block))) for k in range(block)][:n]
        diffs.append(statistics.median([a[i] for i in idx]) - statistics.median([b[i] for i in idx]))
    diffs.sort()
    return [diffs[int(0.025 * draws)], diffs[int(0.975 * draws) - 1]]


def fit_test(days):
    fit, test = window(days, FIT), window(days, TEST)
    if len(fit) < 30 or len(test) < 30:
        return {"fit_days": len(fit), "test_days": len(test), "run": False}
    ratio = ratio_of(fit)
    month = {m: statistics.fmean(x[0] for d, x in fit.items() if d.month == m) for m in {d.month for d in fit}}
    corr = [ape(ratio * m, o) for o, m, _ in test.values()]
    base = [ape(month[d.month], o) for d, (o, _, _) in test.items()]
    raw = [ape(m, o) for o, m, _ in test.values()]
    med = statistics.median
    return {"run": True, "fit_days": len(fit), "test_days": len(test), "ratio": ratio,
            "mdape_corrected": med(corr), "mdape_same_month_average": med(base), "mdape_raw": med(raw),
            "difference_corrected_minus_average": med(corr) - med(base),
            "difference_95ci": block_ci(corr, base),
            "claim_holds": med(corr) < med(base),
            "test_median_ratio_monitor_over_model": ratio_of(test),
            "median_signed_pct_error_corrected": med(100 * (ratio * m - o) / o for o, m, _ in test.values()),
            "days_corrected_closer_than_average": sum(c < b for c, b in zip(corr, base)),
            "fit_month_averages": {str(k): v for k, v in sorted(month.items())}}


def leave_month_out(days):
    fit = window(days, FIT)
    corr, base = [], []
    for m in sorted({d.month for d in fit}):
        train = {d: x for d, x in fit.items() if d.month != m}
        r, mean = ratio_of(train), statistics.fmean(x[0] for x in train.values())
        for d, (o, mod, _) in fit.items():
            if d.month == m:
                corr.append(ape(r * mod, o))
                base.append(ape(mean, o))
    return {"days": len(corr), "mdape_corrected": statistics.median(corr),
            "mdape_other_months_average": statistics.median(base)}


def by_hour(obs, model, days):
    out = {}
    for name, span in (("dry_2023_24_fit", FIT), ("post_upgrade_test", TEST)):
        good, hours = window(days, span), {}
        for t, v in obs.items():
            s = t - H
            if s.date() in good and model.get(t):
                hours.setdefault(s.hour, []).append(v / model[t])
        out[name] = {str(h): statistics.median(x) for h, x in sorted(hours.items())}
    return out


def self_check():
    """synthetic data: a monitor exactly 2x the model must give ratio 2 and zero corrected error."""
    model, obs = {}, {}
    for span in (FIT, TEST):
        t = dt.datetime.combine(span[0], dt.time(1))
        while (t - H).date() <= span[1]:
            model[t] = 10 + (t - H).date().toordinal() % 7
            obs[t] = 2 * model[t]
            t += H
    r = fit_test(daily(obs, model))
    assert r["ratio"] == 2 and r["mdape_corrected"] == 0 and r["mdape_raw"] == 50 and r["claim_holds"]
    assert clean([(1, -999), (2, 5), (2, 6), (3, None), (4, 2000)])[1]["used"] == 1
    one = {dt.datetime(2024, 1, 1) + k * H: 1.0 for k in range(1, 25)}  # 01:00 .. next 00:00
    assert list(daily(one, one)) == [D(2024, 1, 1)]


# ---- figure ---------------------------------------------------------------
def figure(days, ratio):
    months = {}
    for d, (o, m, _) in days.items():
        months.setdefault((d.year, d.month), []).append((o, m))
    keys = [(y, m) for y in range(2022, 2026) for m in range(1, 13) if (2022, 8) <= (y, m) <= (2025, 3)]
    means = {k: (statistics.fmean(a for a, _ in months[k]), statistics.fmean(b for _, b in months[k]))
             for k in keys if len(months.get(k, [])) >= 10}
    top = 50 * math.ceil(max(max(v[0], v[1] * ratio) for v in means.values()) / 50)
    x = lambda i: 34 + i * 278 / (len(keys) - 1)
    y = lambda v: 222 - v * 160 / top

    def path(value, style, keep=lambda k: True):
        d, pen = "", "M"
        for i, k in enumerate(keys):
            if k in means and keep(k):
                d += f"{pen}{x(i):.1f} {y(value(means[k])):.1f}"
                pen = "L"
            else:
                pen = "M"
        return f'<path d="{d}" fill="none" {style}/>'

    accent = 'stroke="#94380f" stroke-width="2"'
    s = ['<svg viewBox="0 0 320 262" role="img" aria-label="Monthly mean PM2.5 at Dhaka, October 2022 to March 2025: the monitor is above the raw model in every month shown; '
         'from November 2024 the model times 2.37 is above the monitor." fill="currentColor" font-size="13">',
         '<line x1="4" y1="12" x2="28" y2="12" stroke="currentColor" stroke-width="2"/><text x="34" y="16">Embassy monitor</text>',
         f'<line x1="4" y1="28" x2="28" y2="28" {accent}/><text x="34" y="32">Model, raw</text>',
         f'<line x1="150" y1="28" x2="174" y2="28" {accent} stroke-dasharray="4 3"/><text x="180" y="32">Model x {ratio:.2f}</text>',
         '<text x="4" y="52">µg/m³</text>']
    for v in range(0, top + 1, 50 if top <= 200 else 100):
        s.append(f'<line x1="34" y1="{y(v):.1f}" x2="312" y2="{y(v):.1f}" stroke="currentColor" stroke-opacity="0.2"/>'
                 f'<text x="30" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    up = x(keys.index((2024, 11)))
    s.append(f'<line x1="{up:.1f}" y1="56" x2="{up:.1f}" y2="222" stroke="currentColor" stroke-dasharray="2 3"/>'
             f'<text x="{up - 3:.1f}" y="66" text-anchor="end">upgrade</text>')
    s.append(path(lambda v: v[0], 'stroke="currentColor" stroke-width="2"'))
    s.append(path(lambda v: v[1], accent))
    s.append(path(lambda v: v[1] * ratio, accent + ' stroke-dasharray="4 3"', lambda k: k >= (2024, 11)))
    for label, k in (("Jan 2023", (2023, 1)), ("Jan 2024", (2024, 1)), ("Jan 2025", (2025, 1))):
        s.append(f'<text x="{x(keys.index(k)):.1f}" y="240" text-anchor="middle">{label}</text>')
    s.append('<text x="173" y="258" text-anchor="middle">monthly means of days with 18+ hours</text></svg>')
    return "\n".join(s) + "\n"


def main():
    self_check()
    obs, c_obs = load_embassy()
    model, c_model = load_model()
    doe, c_doe = load_doe()
    days = daily(obs, model)
    primary = fit_test(days)
    assert primary["run"], "not enough days"

    both = daily(doe, obs)  # here the "model" slot holds the embassy monitor
    doe_days = daily(doe, model)
    pairs = [(o, e) for o, e, _ in both.values()]
    out = {
        "rows": {"embassy_hourly": c_obs, "model_hourly": c_model, "doe_darussalam_hourly": c_doe,
                 "embassy_model_days_18h": len(days), "embassy_model_days_in_fit": primary["fit_days"],
                 "embassy_model_days_in_test": primary["test_days"],
                 "test_window_calendar_days": (TEST[1] - TEST[0]).days + 1,
                 "fit_window_calendar_days": (FIT[1] - FIT[0]).days + 1},
        "windows": {"fit": [str(x) for x in FIT], "test": [str(x) for x in TEST]},
        "primary": primary,
        "within_48r1_leave_one_month_out": leave_month_out(days),
        "raw_bias_by_period": {k: describe(window(days, v)) for k, v in PERIODS.items()},
        "raw_ratio_by_hour": by_hour(obs, model, days),
        "sensitivity_hour_shift": {str(s): {k: v for k, v in fit_test(daily(obs, model, s)).items()
                                            if k in ("ratio", "mdape_corrected", "mdape_same_month_average", "claim_holds")}
                                   for s in (-1, 1)},
        "doe_darussalam": {
            "vs_embassy_common_days": {
                "days": len(both), "first": str(min(both)), "last": str(max(both)),
                "median_ratio_doe_over_embassy": statistics.median(o / e for o, e in pairs),
                "median_abs_pct_difference": statistics.median(ape(o, e) for o, e in pairs),
                "pearson_r": statistics.correlation([p[0] for p in pairs], [p[1] for p in pairs])},
            "fit_and_test": fit_test(doe_days),
            "fit_window_vs_model": describe(window(doe_days, FIT)),
            "post_upgrade_vs_model": describe(window(doe_days, TEST))},
        "sources": json.loads((DATA / "sources.json").read_text()),
    }
    (HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n")
    (HERE / "figure.svg").write_text(figure(days, primary["ratio"]), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("sources", "raw_ratio_by_hour")}, indent=1))


if __name__ == "__main__":
    main()

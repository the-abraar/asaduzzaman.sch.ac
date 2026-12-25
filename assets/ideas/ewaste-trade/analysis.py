#!/usr/bin/env python3
"""TIB e-waste trade figures against UN Comtrade partner records. Run: python3 analysis.py
Fetches only what is missing under data/, then writes results.json and figure.svg."""
import datetime, hashlib, json, os, time, urllib.error, urllib.request

os.chdir(os.path.dirname(os.path.abspath(__file__)))
YEARS = ["2022", "2023", "2024", "2025"]
BD = 50
NAMES = {  # M49/Comtrade reporter codes named in the outputs; others are shown as the code
    36: "Australia", 56: "Belgium", 124: "Canada", 156: "China", 251: "France", 276: "Germany",
    344: "Hong Kong", 360: "Indonesia", 380: "Italy", 392: "Japan", 410: "South Korea",
    458: "Malaysia", 699: "India", 528: "Netherlands", 586: "Pakistan", 702: "Singapore", 704: "Viet Nam",
    724: "Spain", 764: "Thailand", 784: "United Arab Emirates", 826: "United Kingdom", 842: "USA"}
API = ("https://comtradeapi.un.org/public/v1/preview/C/A/HS?period={y}&{who}&flowCode={flow}"
       "&cmdCode={code}&motCode=0&partner2Code=0&customsCode=C00")
TIB_URL = ("https://ti-bangladesh.org/images/2025/report/e-waste-management/"
           "Full-Report-on-e-Waste-Management-En.pdf?v=1.2")


def load(path):
    with open(path) as f:
        return json.load(f)


manifest = load("data/manifest.json") if os.path.exists("data/manifest.json") else {}


def fetch(name, url):
    path = "data/" + name
    if not os.path.exists(path):
        for attempt in range(6):
            time.sleep(3 + 10 * attempt)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "research-script"})
                body = urllib.request.urlopen(req, timeout=180).read()
                break
            except urllib.error.URLError:
                if attempt == 5:
                    raise
        with open(path, "wb") as f:
            f.write(body)
        manifest[name] = {"url": url, "accessed": datetime.date.today().isoformat()}
    with open(path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    entry = manifest.setdefault(name, {"url": url, "accessed": datetime.date.today().isoformat()})
    assert entry.get("sha256", digest) == digest, name + " differs from the saved checksum"
    entry["sha256"] = digest
    with open("data/manifest.json", "w") as f:
        json.dump(manifest, f, indent=1, sort_keys=True)
    return path


log = {}


def rows(name, y, who, flow, code):
    d = load(fetch(name, API.format(y=y, who=who, flow=flow, code=code)))
    assert not d.get("error"), (name, d.get("error"))
    data = d["data"]
    assert len(data) < 500, name + " hit the preview row cap"
    used = [r for r in data if r["reporterCode"] != 97]  # 97 = EU aggregate, would double count
    assert len({r["reporterCode"] for r in used}) == len(used), name + " has duplicate reporters"
    log[name] = {"read": len(data), "used": len(used), "dropped_eu_aggregate": len(data) - len(used)}
    return used


def who_is(r):
    return NAMES.get(r["reporterCode"], "code %d" % r["reporterCode"])


def tonnes(rs):
    return sum((r.get("netWgt") or 0) for r in rs) / 1000


def detail(rs):
    return [{"reporter": who_is(r), "t": round((r.get("netWgt") or 0) / 1000, 4),
             "usd": r.get("primaryValue"), "weight_missing": not r.get("netWgt"),
             "weight_estimated": r.get("isNetWgtEstimated"), "hs_edition": r.get("classificationCode")}
            for r in sorted(rs, key=lambda r: -(r.get("netWgt") or 0))]


fetch("tib.pdf", TIB_URL)
tib = load("data/tib_values.json")
imp, exp = tib["imports_t"]["values"], tib["exports_t_by_year"]["values"]
assert sum(imp.values()) == tib["imports_total_t_text"]["value"]

PARTNER = "partnerCode=%d" % BD
to_bd, from_bd, all_to, all_from, own = {}, {}, {}, {}, {}
for y in YEARS:
    to_bd[y] = rows("exports_to_bd_8549_%s.json" % y, y, PARTNER, "X", "8549")
    from_bd[y] = rows("imports_from_bd_8549_%s.json" % y, y, PARTNER, "M", "8549")
    all_to[y] = rows("exports_to_bd_total_%s.json" % y, y, PARTNER, "X", "TOTAL")
    all_from[y] = rows("imports_from_bd_total_%s.json" % y, y, PARTNER, "M", "TOTAL")
    for code in ("8549", "TOTAL"):
        for flow in ("M", "X"):
            name = "bd_own_%s_%s_%s.json" % (flow, code, y)
            d = load(fetch(name, API.format(y=y, who="reporterCode=%d&partnerCode=0" % BD,
                                            flow=flow, code=code)))
            own[name[:-5]] = len(d["data"])


def compare(tib_by_year, partner):
    out = {}
    for y, t in tib_by_year.items():
        p = tonnes(partner[y])
        out[y] = {"tib_t": t, "partners_t": round(p, 3), "difference_t": round(t - p, 1),
                  "tib_over_partners": float("%.3g" % (t / p)) if p else None,
                  "n_reporters": len(partner[y]), "reporters": detail(partner[y])}
    return out


def coverage(rs_by_year):
    out = {}
    for y, rs in rs_by_year.items():
        eds = {}
        for r in rs:
            eds[r.get("classificationCode")] = eds.get(r.get("classificationCode"), 0) + 1
        out[y] = {"reporters_with_any_trade": len(rs), "by_hs_edition": eds,
                  "named_reporters": sorted(who_is(r) for r in rs if r["reporterCode"] in NAMES)}
    return out


destinations = {}
for country, t in tib["exports_t_by_destination"]["values"].items():
    by_year = {}
    for y in YEARS:
        filed = any(who_is(r) == country for r in all_from[y])
        by_year[y] = round(tonnes([r for r in from_bd[y] if who_is(r) == country]), 1) if filed else None
    destinations[country] = {"tib_t_approx": t, "partner_t_by_year": by_year,
                             "partner_t_2022_2025": round(sum(v or 0 for v in by_year.values()), 1)}
listed = set(destinations)
not_listed = {}
for y in YEARS:
    for r in from_bd[y]:
        if who_is(r) not in listed:
            not_listed[who_is(r)] = not_listed.get(who_is(r), 0) + (r.get("netWgt") or 0) / 1000

unit_values = {}
for code in ("8549", "8548", "7404", "8473", "8517", "8448"):
    rs = to_bd["2022"] if code == "8549" else rows(
        "exports_to_bd_%s_2022.json" % code, "2022", PARTNER, "X", code)
    both = [r for r in rs if r.get("netWgt") and r.get("primaryValue") is not None]
    w, v = tonnes(both), sum(r["primaryValue"] for r in both)
    unit_values[code] = {"t": round(w, 3), "usd": round(v), "usd_per_t": round(v / w) if w else None,
                         "rows_used": len(both), "rows_without_weight": len(rs) - len(both)}

share = lambda a, b: round(100 * a / b, 1)
value = lambda rs: sum(r.get("primaryValue") or 0 for r in rs)
editions = {y: {"export_value_to_bd_usd": round(value(rs)), "share_from_hs2022_reporters_pct":
                round(100 * value([r for r in rs if r["classificationCode"] == "H6"]) / value(rs), 1)}
            for y, rs in all_to.items()}

results = {
    "exploratory_note": "keys starting with exploratory_ were not in plan.md",
    "exploratory_hs2022_share_of_exports_to_bd": editions,
    "exploratory_exports_2022_2025_totals_t": {
        "tib_approx": sum(exp.values()), "partners": round(sum(tonnes(from_bd[y]) for y in YEARS), 1),
        "note": "not a test: yearly and destination gaps cancel in the total"},
    "access_dates": sorted({m["accessed"] for m in manifest.values()}),
    "tib": {
        "imports_total_t": sum(imp.values()),
        "imports_2022_t": imp["2022"],
        "share_2022_pct": share(imp["2022"], sum(imp.values())),
        "imports_2023_2024_t": imp["2023"] + imp["2024"],
        "exports_2023_2024_t_approx": exp["2023"] + exp["2024"],
        "exports_2022_2024_t_approx": exp["2022"] + exp["2023"] + exp["2024"],
        "exports_2022_2025_bar_sum_t_approx": sum(exp.values()),
        "exports_total_t_text": tib["exports_total_t_text"]["value"],
        "destination_bar_sum_t_approx": sum(tib["exports_t_by_destination"]["values"].values()),
        "usd_per_t_imports": round(tib["imports_value_usd_text"]["value"] / sum(imp.values()), 1),
    },
    "imports_check": compare(imp, to_bd),
    "exports_check": compare(exp, from_bd),
    "partner_imports_2025_t": round(tonnes(from_bd["2025"]), 3),
    "partner_exports_to_bd_2025_t": round(tonnes(to_bd["2025"]), 3),
    "destinations_2022_2025": destinations,
    "destinations_note": "null = that country filed no imports from Bangladesh at all for the year",
    "partner_reporters_not_in_tib_destination_chart_t_2022_2025":
        {k: round(v, 1) for k, v in sorted(not_listed.items(), key=lambda kv: -kv[1])},
    "partner_unit_values_2022": unit_values,
    "exploratory_coverage_exporters_to_bd": coverage(all_to),
    "exploratory_coverage_importers_from_bd": coverage(all_from),
    "bangladesh_own_report_rows": own,
    "rows": log,
}
with open("results.json", "w") as f:
    json.dump(results, f, indent=1)


# figure: two panels, each on its own linear scale
def panel(top, title, table, years):
    peak = max(max(table[y]["tib_t"], table[y]["partners_t"]) for y in years)
    s = ['<text x="0" y="%d" font-weight="bold">%s</text>' % (top, title)]
    y0 = top + 10
    for y in years:
        s.append('<text x="0" y="%d">%s</text>' % (y0 + 22, y))
        for i, (key, fill, extra) in enumerate((("tib_t", "currentColor", ' opacity="0.55"'),
                                                ("partners_t", "#94380f", ""))):
            v = table[y][key]
            w = max(1.5, 180 * v / peak)
            approx = "about " if key == "tib_t" and table is results["exports_check"] else ""
            label = "%s%s t" % (approx, format(v, ",.0f") if v >= 10 else "%.2g" % v)
            s.append('<rect x="38" y="%d" width="%.1f" height="12" fill="%s"%s/>' % (y0 + 4 + 14 * i, w, fill, extra))
            s.append('<text x="%.1f" y="%d">%s</text>' % (42 + w, y0 + 15 + 14 * i, label))
        y0 += 36
    return s, y0


parts = ['<rect x="0" y="4" width="12" height="12" opacity="0.55"/><text x="17" y="15">TIB, from Bangladesh customs</text>',
         '<rect x="0" y="22" width="12" height="12" fill="#94380f"/><text x="17" y="33">Partner countries, HS 8549</text>']
a, end = panel(58, "Into Bangladesh", results["imports_check"], YEARS[:3])
b, end = panel(end + 26, "Out of Bangladesh", results["exports_check"], YEARS)
parts += a + b + ['<text x="0" y="%d">Each panel has its own scale.</text>' % (end + 22),
                  '<text x="0" y="%d">2025 is likely incomplete.</text>' % (end + 39)]
label = ("Bar chart of e-waste tonnes. Into Bangladesh, TIB reports 14,625 tonnes in 2022, 96 in 2023 and 264 in 2024; "
         "partner countries report under 5 tonnes in each year. Out of Bangladesh, TIB and partner figures differ in every year.")
svg = ('<svg viewBox="0 0 320 %d" role="img" aria-label="%s" fill="currentColor" font-size="13">%s</svg>'
       % (end + 48, label, "".join(parts)))
with open("figure.svg", "w") as f:
    f.write(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ') + "\n")

assert all(results["imports_check"][y]["partners_t"] < 10 for y in imp), "figure label needs updating"
t = results["tib"]
print(json.dumps(t))
for k in ("imports_check", "exports_check"):
    print(k, {y: (v["tib_t"], v["partners_t"]) for y, v in results[k].items()})

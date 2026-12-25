---
title: "Free model PM2.5 over Dhaka: how low, and does a fitted ratio survive an upgrade?"
description: "Preliminary study of how far free CAMS model PM2.5 is from a Dhaka reference monitor, and whether a simple correction survives a model upgrade."
---

*Drafted by AI agents. Not yet checked by the author. Not peer reviewed.*

**Historical case study. Do not apply these numbers to current values.**

## The ask
Expert review of the method, and advice on extending it with a reference monitor that still runs.

## The question
Apps can show PM2.5 from the free Copernicus CAMS global model. Over Dhaka, how far is it from a reference monitor? Does one scaling ratio, fitted before the 12 November 2024 model upgrade, still work after it?

## What was done
- Compared CAMS (via Open-Meteo) with the US Embassy Dhaka monitor, on days with at least 18 paired hours.
- Fitted one monitor-to-model ratio on November 2023 to March 2024 (146 days).
- Tested it on 12 November 2024 to 24 March 2025 (133 days).
- Set the bar in advance: the scaled model had to beat the previous season's monitor average for the same month.
- Checked against a Department of Environment (DoE) station, Darussalam.

A few days had been inspected before the plan was written, so this was not a blind test.

## What was found
**The scaled model did not pass.** The error below is the median absolute percentage error of daily means, after the upgrade.

| Estimate | Error |
|---|---|
| Raw model | 48.0% |
| Model x 2.37 | 24.4% |
| Same-month monitor average, 2023-24 | 18.1% |

Scaling halved the raw error but did worse than the simple average. The gap (6.3 points) is uncertain: its 95% interval runs from -3.0 to 15.2, so the average is not shown to be truly better.

Within 2023-24, leaving one month out at a time, the scaled model did better: 20.8% against 33.8%. The average there is of the other four months, not of the same month a year earlier, so it is an easier bar and not comparable with the table above.

The raw model was low in every period. The median monitor-to-model ratio was:

| Period | Ratio |
|---|---|
| Nov 2022 to Mar 2023 | 2.03 |
| Apr to Oct 2023 | 2.08 |
| Nov 2023 to Mar 2024 | 2.37 |
| Apr to Oct 2024 | 2.02 |
| 12 Nov 2024 to 24 Mar 2025 | 1.92 |

After the upgrade the fitted 2.37 was too high. In an unplanned (exploratory) check, the scaled value overshot by a median 23%.

The DoE station agreed closely with the embassy (615 common days, median difference 12.3%). Using it instead gave the same verdict on 34 test days (12 November to 31 December 2024; the station data end there): 22.2% scaled, 19.6% average.

<figure>
<svg viewBox="0 0 320 262" role="img" aria-label="Monthly mean PM2.5 at Dhaka, October 2022 to March 2025: the monitor is above the raw model in every month shown; from November 2024 the model times 2.37 is above the monitor." fill="currentColor" font-size="13">
<line x1="4" y1="12" x2="28" y2="12" stroke="currentColor" stroke-width="2"/><text x="34" y="16">Embassy monitor</text>
<line x1="4" y1="28" x2="28" y2="28" stroke="#94380f" stroke-width="2"/><text x="34" y="32">Model, raw</text>
<line x1="150" y1="28" x2="174" y2="28" stroke="#94380f" stroke-width="2" stroke-dasharray="4 3"/><text x="180" y="32">Model x 2.37</text>
<text x="4" y="52">µg/m³</text>
<line x1="34" y1="222.0" x2="312" y2="222.0" stroke="currentColor" stroke-opacity="0.2"/><text x="30" y="226.0" text-anchor="end">0</text>
<line x1="34" y1="168.7" x2="312" y2="168.7" stroke="currentColor" stroke-opacity="0.2"/><text x="30" y="172.7" text-anchor="end">100</text>
<line x1="34" y1="115.3" x2="312" y2="115.3" stroke="currentColor" stroke-opacity="0.2"/><text x="30" y="119.3" text-anchor="end">200</text>
<line x1="34" y1="62.0" x2="312" y2="62.0" stroke="currentColor" stroke-opacity="0.2"/><text x="30" y="66.0" text-anchor="end">300</text>
<line x1="276.1" y1="56" x2="276.1" y2="222" stroke="currentColor" stroke-dasharray="2 3"/><text x="273.1" y="66" text-anchor="end">upgrade</text>
<path d="M51.9 190.8L60.9 161.8L69.9 117.7L78.8 98.8M96.8 167.6L105.7 161.0L114.7 183.3L123.7 192.8L132.6 204.8L141.6 191.6L150.6 196.9L159.5 181.1L168.5 163.6L177.5 133.5L186.5 111.1L195.4 137.9L204.4 159.0L213.4 179.3L222.3 184.7L231.3 198.3L240.3 203.2L249.2 203.7L258.2 197.9L267.2 181.7L276.1 161.5L285.1 120.4L294.1 108.2L303.0 132.1L312.0 158.9" fill="none" stroke="currentColor" stroke-width="2"/>
<path d="M51.9 201.8L60.9 183.6L69.9 178.0L78.8 164.2M96.8 193.1L105.7 193.5L114.7 199.8L123.7 207.3L132.6 215.8L141.6 205.1L150.6 209.2L159.5 195.7L168.5 191.0L177.5 191.4L186.5 181.4L195.4 184.8L204.4 191.6L213.4 197.4L222.3 203.1L231.3 208.4L240.3 214.9L249.2 214.5L258.2 208.1L267.2 194.9L276.1 182.0L285.1 176.0L294.1 164.2L303.0 169.0L312.0 191.2" fill="none" stroke="#94380f" stroke-width="2"/>
<path d="M276.1 127.3L285.1 113.1L294.1 85.1L303.0 96.6L312.0 149.0" fill="none" stroke="#94380f" stroke-width="2" stroke-dasharray="4 3"/>
<text x="78.8" y="240" text-anchor="middle">Jan 2023</text>
<text x="186.5" y="240" text-anchor="middle">Jan 2024</text>
<text x="294.1" y="240" text-anchor="middle">Jan 2025</text>
<text x="173" y="258" text-anchor="middle">monthly means of days with 18+ hours</text></svg>
<figcaption>Monthly mean PM2.5 at the US Embassy site. The dashed line is the model times 2.37 from November 2024 (that month includes 11 days before the upgrade). Breaks mark months with fewer than 10 usable days.</figcaption>
</figure>

## What an expert would expect
A model cell about 45 km wide would be expected to read low over a dense city in winter. Unreviewed projects already report this for Dhaka. As a ratio, the shortfall here was about as large from April to October (2.08 in 2023, 2.02 in 2024), though smaller in µg/m³. The before-and-after upgrade test was not found in the searches listed in the literature notes.

## What this does not show
- That any fitted ratio would fail after the upgrade. Only the pre-set 2023-24 dry-season fit was tested. Its ratio (2.37) was the highest of the periods in the table above; the others ran from 1.92 to 2.08.
- That the upgrade caused the change. It is mixed with one winter's weather and emissions, and the 2022-23 ratio (2.03) was already near the later one.
- How far the model is from the true city-wide average: a monitor is one point, a model cell is a large area.
- Anything about today's model, upgraded again on 12 May 2026.

## Where expert experience is needed
- Is one dry season of testing worth reporting further?
- Which running reference monitor in Dhaka could be obtained?
- How should point-to-cell mismatch be handled?

## Next steps
Times are estimates, not quotes.

| Step | Time | Cost |
|---|---|---|
| Read sources, rerun code | 1 day | None |
| Request recent DoE data | Weeks to months | Unknown |
| Run a sensor beside a reference monitor | One dry season (5 months) | [AirGradient outdoor unit](https://www.airgradient.com/outdoor/): USD 225 assembled, 125 kit; import cost and site access unknown |

Later, untested: a before-and-after test of a particle filter, measured with such a sensor.

## Five likely questions
**Is the reference reliable?** A second station broadly agrees. Neither instrument's calibration records were checked.

**Why one ratio, not machine learning?** The plan fixed one ratio before the analysis code was run. Other methods were not tested.

**Does the hour matching matter?** Shifting it by one hour gave scaled errors of 23.0% and 26.4%, both above 18.1%.

**Does the bias vary within the day?** Yes. In 2023-24 the hourly ratio ran from 1.57 to 3.17; after the upgrade, 1.60 to 2.11. Open-Meteo lists the model as 3-hourly, so hourly values between those steps are interpolated.

**How complete is the data?** The embassy files used start on 22 September 2022 and have gaps. 880 negative hourly readings were removed.

## Sources
- [US Embassy monitor, OpenAQ archive](https://openaq-data-archive.s3.amazonaws.com/?list-type=2&prefix=records/csv.gz/locationid=8415/)
- [Open-Meteo air quality API](https://open-meteo.com/en/docs/air-quality-api) (CAMS global data)
- [CAMS-BD DoE station data](https://data.mendeley.com/datasets/hwmzyh5w4w/1) (CC BY 4.0)
- Model upgrades: [2023](https://forum.ecmwf.int/t/cams-model-cy48r1-successfully-upgraded-on-27-june-2023/1299), [2024](https://forum.ecmwf.int/t/cams-model-cy49r1-successfully-upgraded-on-12-november-2024/7622), [2026](https://atmosphere.copernicus.eu/cams-global-system-gets-upgrade)
- Earlier Dhaka work: [Sarwar et al. 2023](https://cfpub.epa.gov/si/si_public_record_report.cfm?dirEntryId=359167&Lab=CEMM) (another model), [Dhaka-aqi](https://github.com/turjoy-24/Dhaka-aqi), [openwindow-dhaka](https://github.com/fardinabdullah/openwindow-dhaka)

## How to rerun
Download [analysis.py](/assets/ideas/dhaka-pm25/analysis.py) and [sources.json](/assets/ideas/dhaka-pm25/data/sources.json). Put `sources.json` in a `data` folder beside the script and run `uv run analysis.py`. It downloads the data (over 100 MB), then writes `results.json` and the chart. If it stops with an `AssertionError` at the CAMS-BD checksum, delete `data/CAMS-BD.zip` and run it again. Data were accessed on 26 December 2026; sources may have changed since, and rebuilt files get new checksums. Earlier work and searches: [literature notes](/assets/ideas/dhaka-pm25/literature.txt).

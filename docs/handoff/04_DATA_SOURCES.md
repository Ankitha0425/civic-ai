# 04 — Data sources (all datasets, with date, source, licence, use)

This is `docs/DATA_SOURCES.md` (status 14 Nov 2026) plus the research-prototype datasets and re-fetch instructions at the end.
Licences marked "not verified" MUST be checked before the data or the app is shared publicly.

Status as of 14 Nov 2026. "Used" means used by the running app or by the ML experiments. Dates are the period the data covers; "fetched" is when we downloaded it.

## 1. Issue categories in the app

| Category (code) | Officer department | Priority weight | Typical issues |
|---|---|---|---|
| road | Roads & Potholes | 0.9 | potholes, damaged roads and footpaths, road cutting |
| drainage | Drainage & Sewage | 0.9 | blocked or overflowing drains, sewage, open manholes, stagnant water |
| water_supply | Water Supply | 0.8 | no water, pipe leaks |
| streetlight | Street Lighting | 0.7 | lights not working, new lights needed |
| garbage | Solid Waste | 0.5 | uncollected waste, dumping, sweeping not done, dead animals |
| other | General | 0.3 | anything municipal that fits none of the above |
| unclear | Pending triage | 0.3 | photo or text where the AI cannot tell (confidence < 0.4) |

Priority = 100 x (0.35 severity + 0.25 category weight + 0.15 report count + 0.15 age vs 2 x 7-day SLA + 0.10 near school/hospital). Labels: Fix immediately (score >= 70 and severity >= 4), High (>= 55), Medium (>= 38), Low.
Statuses: submitted (10%) > approved (35%) > in progress (65%) > resolved (100%), or rejected (reason required).

### How real BBMP categories map to ours (used when seeding demo data)
| BBMP record (Category / Sub Category) | Ours |
|---|---|
| Electrical | streetlight |
| Solid Waste (Garbage) Related | garbage |
| Road Maintenance(Engg), Road Infrastructure, Major Roads | road |
| Storm Water Drain (SWD); sub-categories Road side drains, water stagnation, Maintenance of SWD, Sewerage water left in SWD | drainage |
| Water Crisis; sub-categories Water related issue, water leakage on road | water_supply |
| Skipped: footpath encroachment, debris removal, unauthorised constructions, Others, and departments we do not cover (Forest, Health, veterinary, Revenue, E-khata, Town Planning, Parks, Advertisement, Lakes and others) | not seeded |

## 2. Datasets

| # | Dataset | What it is | Period | Source (where we got it) | Licence | Used for |
|---|---|---|---|---|---|---|
| 1 | GBA ward map, 369 wards | Polygons of the 369 wards of the five Greater Bengaluru corporations, with population and zone | Notified 19 Nov 2025, renames of 1 Dec 2025; fetched 14 Nov 2026 | OpenCity, dataset "GBA Wards Delimitation 2025", file "GBA Final Wards Map With Population - Dec 2025" (KML): https://data.opencity.in/dataset/gba-wards-delimitation-2025 | Not verified; check the dataset page | Ward from the map pin (current `wards.geojson`) |
| 2 | Ward-to-division table | Which corporation, zone, division and sub-division each ward belongs to | Dec 2025 | Same OpenCity dataset (CSV "GBA Wards Mapping to Divisions and Sub-divisions Tables") | Not verified | Checked the KML (369 of 369 match); not loaded into the app |
| 3 | BBMP ward map, 243 wards | Ward polygons under the 2022 delimitation | 2022; fetched 13 Nov 2026 | DataMeet, `BBMP.geojson`: https://github.com/datameet/Municipal_Spatial_Data/tree/master/Bangalore (originally KSRSAC/KGIS) | CC BY-SA 2.5 IN | Placing real BBMP complaints (they use the old ward names); kept as `wards_243_bbmp2022.geojson` |
| 4 | BBMP ward map, 198 wards | Older ward polygons | 2012 | Same DataMeet repository (`BBMP_oldWards.geojson`) | CC BY-SA 2.5 IN | Downloaded, not used |
| 5 | BBMP citizen grievances | 766,648 real complaint records: id, category, sub-category, date, ward name, status, staff remark. No text, no coordinates, no closing date | 8 Feb 2020 to 19 Jun 2025 (2020: 91,620; 2021: 103,504; 2022: 118,394; 2023: 119,140; 2024: 207,016; 2025: 126,974) | OpenCity, "BBMP Grievances Data": https://data.opencity.in/dataset/bbmp-grievances-data (also a consolidated copy: https://github.com/Vonter/bbmp-citizen-grievances) | Not verified; check before redistributing | Demo complaints (2024-25 only); statistics for the report |
| 6 | Hospitals and schools | 4,082 points: 2,092 hospitals and clinics, 1,990 schools and colleges | Fetched 13 Nov 2026 | OpenStreetMap through the Overpass API (`backend/scripts/fetch_pois.py`) | ODbL 1.0 | 10% of the priority score (within 300 m) |
| 7 | Pothole photos | 385 road photos labelled none / low / medium / severe (48 / 143 / 125 / 69) | Not stated by the source; location not verified as Bengaluru | Hugging Face `Arpitraj01/Pothole_classification` | MIT | Image experiments (CNN, vision LLM) |
| 8 | Garbage-bin photos | 400 photos sampled from 1,974 overflowing-bin images | Not stated; location not verified | Hugging Face `Akhila-9849/Garbage_Bin_overflow_images` | CC BY 4.0 | Image experiments |
| 8b | Civic issue photos (Pune) | 1,400-photo stratified sample (350 each: pothole, garbage, plain road, non-garbage) of a 4,938-file dataset; Indian urban scenes from open repositories, government portals and field surveys | 2025 release | Mendeley Data, DOI 10.17632/zndzygc3p3.2, https://data.mendeley.com/datasets/zndzygc3p3 (authors Maske, Jakate, Thakare, Lokhande et al., Vishwakarma Institute of Information Technology) | CC BY 4.0 (credit required; our changes: seeded sample, re-saved as JPEG with the short side at most 512 px) | Third photo source: pooled and cross-source image tests. Not Bengaluru; the app never shows a source or city |
| 9 | Synthetic complaint texts | 797 texts (766 after removing mislabelled ones) in 7 classes and 6 writing styles including Hinglish and Kanglish | Generated Nov 2026 | Written by the LLM `openai/gpt-oss-20b` through Groq (`ml/text_experiments.py`) | Ours | Text experiments (TF-IDF, LLM, hybrid, fine-tuned models). **Synthetic, not real citizens** |
| 10 | NYC 311 service requests | 42,000-row sample with created and closed dates | 2024 | NYC Open Data: https://data.cityofnewyork.us/resource/erm2-nwe9.json | NYC Open Data terms | Resolution-time model. **New York, not Bengaluru; not used in app scoring** |
| 11 | Rainfall by taluk and hobli | Seasonal and annual rainfall (Bengaluru Urban), plus one station-level file | Years not stated in the files | OpenCity rainfall datasets (from KSNDMC): https://data.opencity.in/dataset/bengaluru-urban-annual-rainfall-taluks-and-hoblis | Not verified | Downloaded, not used yet |
| 12 | Map tiles | Background map | Live | OpenStreetMap tile server, drawn by Leaflet 1.9.4 | ODbL / OSM tile policy | Maps. The public tile server is for light use only |
| 13 | Demo complaints in the app | 399 complaints: category, ward and status from dataset 5; location, text, time and severity generated | Time spread over the last 3 weeks | `backend/scripts/seed_demo.py` | Ours | Demo only. `--synthetic` gives the old fully synthetic seed |

## 3. AI models used

| Model | Role | Where it runs |
|---|---|---|
| `qwen/qwen3.8-27b` (vision-language) | Classifies photos and text in the live app; zero-shot baseline in experiments | Groq API |
| `openai/gpt-oss-20b` | Writes the synthetic complaint texts | Groq API |
| ResNet18 and MobileNetV3-small | Image classifiers (frozen features + logistic regression, and fine-tuned) | Local CPU |
| TF-IDF word and character models + logistic regression | Text classifiers; local fallback in the app | Local CPU |
| Open vision model (Qwen2.5-VL-7B, 4-bit), XLM-R, MuRIL and other transformers, CLIP, SigLIP, DINOv2, ConvNeXt | Experiments; results in `docs/RESULTS_SUMMARY.md` | College GPU (RTX A4000, run 14 Nov 2026) |
| Gradient boosting | Resolution-time and SLA-breach model on NYC data | Local CPU |

## 4. Known limits
- Text results are on synthetic text, so they are optimistic. Real complaints have no text in our data.
- Photos are not shown to be from Bengaluru and cover only potholes and garbage.
- The real grievance data has no coordinates or closing dates, and uses old ward names: about 58% of 2024-25 records could be placed on the new map.
- Licences marked "not verified" must be checked before the data is shared or deployed.


## 5. Research-prototype datasets (not used by the platform)
| Dataset | Status in the prototype | Notes |
|---|---|---|
| MoRTH Annexure 47 (million-plus cities x traffic violations), 2019–2024 | trusted | roads analytics |
| BWSSB monthly ward consumption, Jul 2025 – Mar 2026 | trusted (8 months) | water analytics; mapped to 198 BBMP wards by the crosswalk |
| MoRTH "Road Accidents in India" 2019, 2023 | approved | document retrieval |
| MoRTH 2024 report | quarantined (needs OCR) | refused |
| BWSSB Apr–Jun 2025, Jan 2026; census; waste | quarantined / not trusted | refused |
| Bengaluru tanker data (2019) | CC BY-NC and has an address column | never admitted, never committed; aggregate only |
| BTP road crashes, MoRTH 2024 CSVs, Dataful MoRTH city tables, BWSSB extra months | checked on 9 Nov 2026 as candidate datasets | the per-dataset admission outcome is recorded in the research repo's manifests (`data/`) and `docs/acquisition/`, not here; the owner later asked what was wrong with the ones that were not used. Two rules are certain: BWSSB staged data has no licence and the tanker data is CC BY-NC, so neither may be admitted |

## 6. How to re-fetch or rebuild data
| Item | Command / source |
|---|---|
| Hugging Face photos (785) | `cd ml ; python fetch_images.py` (writes `data/raw/hf/`) |
| Pune photos (1,400 sample) | `cd ml ; python fetch_pune.py` (Mendeley public API `https://data.mendeley.com/public-api/datasets/zndzygc3p3`; folder ids mapped by file count `{1259: non_garbage, 1004: pothole, 713: garbage, 1962: plain_road}`; max 12 MB per file; short side 512 px; writes `data/raw/pune/<label>/NNNN.jpg` + `manifest.csv`). Run WITHOUT `python -I` (it imports `common`) |
| 369-ward map | OpenCity "GBA Wards Delimitation 2025" (needs a manual browser download: Cloudflare blocks scripts); import with `backend/scripts/import_wards.py` (KML supported) |
| 243-ward map | DataMeet `Municipal_Spatial_Data/Bangalore/BBMP.geojson` |
| Hospitals and schools | `backend/scripts/fetch_pois.py` (OpenStreetMap Overpass) |
| BBMP grievances | OpenCity "BBMP Grievances Data" (or the consolidated copy https://github.com/Vonter/bbmp-citizen-grievances); `ml/lab/prepare_bengaluru.py` builds the slim table from `data/raw/bangalore-extra/` (not in git; the slim file is committed) |
| NYC 311 sample | `https://data.cityofnewyork.us/resource/erm2-nwe9.json` via `ml/resolution_experiments.py` |
| Synthetic text | `ml/text_experiments.py` (needs a Groq key; the generated file `ml/data/text_synth.jsonl` is committed; `text_synth_v1_backup.jsonl` is the pre-cleaning version with label leaks) |
| Demo complaints | `backend/scripts/seed_demo.py` (real category/ward/status; synthetic location, text, time; `--synthetic` for the old fully synthetic seed) |
| Forecast baseline | `backend/scripts/build_forecast.py` -> `backend/app/data/forecast_baseline.csv` |

Facts to remember about data quality: BBMP records use the old 198/243-ward names, so only ~58% of 2024–25 records could be placed on the 369-ward map (333,990 rows read, 195,104 kept, 82,270 dropped for unmapped category/status, 56,616 dropped for unmatched ward in the seeding run). Real complaints have no text, photos, coordinates or closing dates. The photo datasets have not been shown to be from Bengaluru.

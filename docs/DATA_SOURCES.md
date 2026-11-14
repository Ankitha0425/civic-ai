# CivicMind AI: categories and data sources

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

# Ward boundaries: attribution

`wards.geojson` (current) has the 369 wards of the five Greater Bengaluru Authority corporations, notified 19 Nov 2025, including the
ward renames of 01 Dec 2025. Source: OpenCity, dataset "GBA Wards Delimitation 2025"
(https://data.opencity.in/dataset/gba-wards-delimitation-2025), file "GBA Final Wards Map With Population - Dec 2025" (KML),
downloaded 2026-11-14. Licence: check the dataset page before redistributing (not verified here).
Our change: `scripts/import_wards.py` turns the KML into `ward_id` = "<Corporation>-<ward no>" (ward numbers restart in each
corporation) and `ward_name` = "<name> (<Corporation>)". Invalid polygons were repaired with a zero buffer. The ward-to-division
table (`gba-wards-divisions-mapping.csv`) agrees with the KML on all 369 (corporation, ward no) pairs.

`wards_243_bbmp2022.geojson` is the previous map (2022 delimitation, 243 wards) from `BBMP.geojson` in
[datameet/Municipal_Spatial_Data](https://github.com/datameet/Municipal_Spatial_Data/tree/master/Bangalore), CC BY-SA 2.5 IN
(derived files keep that licence). Source SHA-256 of BBMP.geojson: `4a1186d15da9396c259a2c01b135ee5e903948d45de6e91c49e0ddd72f359a7b`.
Keep it: BBMP grievance records from 2020-2025 use the OLD ward names.

`wards_sample.geojson` is 3 fake rectangles kept only for demos; it is not real data.

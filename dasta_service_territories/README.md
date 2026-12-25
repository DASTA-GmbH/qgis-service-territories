# DASTA Service Territories 0.1.1

[Illustrated walkthrough](https://www.dasta-gmbh.de/en/insights/qgis-service-territories/)

[Deutsch](README.de.md) · Experimental GitHub prerelease for QGIS Desktop 3.40 and later. No QGIS plugin catalogue approval.

Two maintenance teams have 60 hours each. The six example sites require 120 hours in total. Is there enough time in each territory? The map shows where one team needs help and how much work would need to move.

## Try it in two minutes

1. In QGIS, choose **Plugins → Manage and Install Plugins → Install from ZIP**. Select `dasta_service_territories-0.1.1.zip`. Enable the plugin if needed.
2. Open **Vector → DASTA Service Territories → Plan service territories…**. Choose **Example with 6 sites** as the point layer. The coordinates and workload figures in [sample.geojson](sample.geojson) are fictional.
3. Set **2 teams** and **60 annual hours per team**. Click **Plan territories**. Zoom to the new layer if necessary and expand the legend.
4. Triangles to the west mark the overloaded team. Circles to the east mark a team with spare time.

| Team | Annual hours by site | Total | Spare time |
|---|---|---:|---:|
| 1 · West | 24 + 24 + 18 | 66 h | −6 h |
| 2 · East | 12 + 24 + 18 | 54 h | +6 h |

At the westernmost site, 12 visits of 120 minutes each take 24 hours. Total capacity looks sufficient, yet the western team is six hours short. Could the second team take three two-hour visits? The plugin keeps each site with one team. To try a different scenario, change the budget to 66 hours per team. The western sites will also appear as circles.

## Plan your own work

- Load a local 2D point layer from a GeoJSON, GeoPackage or Shapefile, or use a QGIS memory layer. Exit edit mode. All features in the layer count, including unselected ones. Existing provider filters still apply.
- Choose two different numeric source fields. **Visits per year** must be a whole number from 1 to 100000. **Minutes per visit** must be a whole number from 1 to 1440. Convert hours to minutes first. The plugin cannot infer units from a number. Export joined and calculated fields as ordinary columns before use.
- Choose 1 to 12 teams with at least one distinct site per team. Enter the same **annual hours** available to each team as a whole number from 1 to 100000. Deduct travel, breaks and other work first.
- Prefer a suitable local projected coordinate reference system in metres. EPSG:4326 also works up to ±80° latitude with an extent of at most 6° on each axis. For larger areas, reproject the data correctly. Simply assigning another CRS will misplace the sites.
- Up to 10000 features per run. Empty or multipart geometry, Z/M coordinates, invalid numbers and missing values stop the calculation. When an individual row is at fault, use the displayed FID to find it.

## Read and keep the result

Every run creates a separate **temporary point layer**. To keep it, use **Export → Save Features As…** to create a new file before closing QGIS. Source data stay unchanged. The plugin requires no accounts, extra packages or web services. For a fully local workflow, use local storage and local map sources too.

| Field | Meaning |
|---|---|
| `source_fid` | Source feature ID at planning time. IDs may change after edits or export. |
| `team` | Assigned team number |
| `visits_yr`, `minutes` | Annual visits and minutes per visit |
| `job_min` | Product of the two inputs in minutes per year. Sum this field to find total workload. |
| `team_min`, `budget_h` | Annual workload in minutes and available hours for the team |
| `spare_min`, `over` | Available minutes minus team workload. If negative, `over` is 1. Otherwise it is 0. |

Team totals repeat on each point. Count them only once per team. Features at exactly the same coordinates remain separate records and overlap on the map.

## How the groups form

The planner groups identical coordinates, then orders sites along the longer axis of their bounding box. For WGS 84, it scales the east-west extent by the cosine of the latitude at the centre of the full dataset's bounding box. This is a local approximation. Equal extents favour the X axis. Ties in position use the second coordinate.

With three teams, the first part gets one team and the second gets two. The cut comes as close as possible to one third of the work minutes. In general, the first part gets half the teams rounded down and targets the corresponding share of work. Ties favour the earlier cut. Each side retains enough distinct sites for its teams. Splitting continues until each group has one team.

The planner compares workload with capacity after assigning sites. Changing hours alters the warnings. The team count and site data determine the grouping. The result is a proposal without an optimality guarantee. It does not calculate routes, travel times, road restrictions or polygon boundaries. Check access, staffing and appointments before dispatch.

DASTA GmbH · Licence [GPL-3.0-or-later](LICENSE)

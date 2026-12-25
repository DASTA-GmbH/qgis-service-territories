# DASTA Service Territories

[Illustrated walkthrough](https://www.dasta-gmbh.de/en/insights/qgis-service-territories/) · [Anleitung mit Karte](https://www.dasta-gmbh.de/wissen/qgis-service-territories/)

[Deutsch](dasta_service_territories/README.de.md) · [English](dasta_service_territories/README.md) · [Sample GeoJSON](dasta_service_territories/sample.geojson)

**Two teams have 60 hours each. Six sites require 120 hours. Why is one team still short of time?** This QGIS Desktop extension groups maintenance sites by location and annual workload. The bundled example assigns 66 hours to the western team and 54 to the eastern team. The temporary map layer shows each team's workload and marks overloads with triangles.

## Try the prerelease

1. Download `dasta_service_territories-0.1.1.zip` from [GitHub Releases](https://github.com/DASTA-GmbH/qgis-service-territories/releases) or build it from source with `python3 build.py`. Use the plugin ZIP for installation. GitHub's automatic source archives have a different folder structure.
2. In QGIS Desktop 3.40 or later, choose **Plugins → Manage and Install Plugins → Install from ZIP**.
3. Open **Vector → DASTA Service Territories → Plan service territories…**. Select **Example with 6 sites**, two teams and 60 hours per team. Click **Plan territories** and zoom to the new layer.

**Auf Deutsch** öffnet sich die Erweiterung über **Vektor → DASTA Service Territories → Servicegebiete planen…**. Wählen Sie das Beispiel mit sechs Standorten, zwei Teams und jeweils 60 Jahresstunden. Im Westen fehlen sechs Stunden. Die [deutsche Anleitung](dasta_service_territories/README.de.md) zeigt, wie Sie die Aufteilung mit eigenen Daten prüfen.

## Scope

The planner multiplies visits per year by minutes per visit and groups whole sites using weighted spatial splits. Equal annual budgets are checked after assignment. Allow for travel and breaks when setting budgets. No routing or travel-time estimates. Work stays local and source data remain unchanged.

Use a local 2D point file or a QGIS memory layer with a suitable projected CRS in metres or regional EPSG:4326 coordinates. The current limits are 12 teams and 10000 features. See the [usage guide](dasta_service_territories/README.md) for units, coordinate limits and output fields.

## Test and report issues

This is an experimental GitHub prerelease. It has no QGIS plugin catalogue approval. The 0.1.1 ZIP was tested with QGIS Desktop 3.40.6, 3.44.17 and 4.4.1 on Linux. Run `python3 -m unittest discover -s tests -v` for the standalone planner. For integration and installation tests, build the ZIP and use a disposable Linux container with QGIS Desktop, PyQGIS, Xvfb and xauth. Run `sh tests/check-container.sh` as a non-root user in that container.

[Report an issue](https://github.com/DASTA-GmbH/qgis-service-territories/issues) with your QGIS version, operating system and a minimal synthetic example. Leave out customer data and real service locations.

DASTA GmbH · [GPL-3.0-or-later](LICENSE)

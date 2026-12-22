# SPDX-License-Identifier: GPL-3.0-or-later
"""Read only local provider attributes. Construct the complete output in memory."""

from pathlib import Path

from qgis.PyQt.QtCore import QMetaType
from qgis.core import (
    Qgis, QgsCategorizedSymbolRenderer, QgsFeature, QgsFeatureRequest,
    QgsField, QgsFields, QgsGeometry, QgsMarkerSymbol, QgsMemoryProviderUtils,
    QgsPointXY, QgsProviderRegistry, QgsRendererCategory, QgsVectorLayer,
)

from .planner import Job, PlanError, plan

SAMPLE = Path(__file__).with_name("sample.geojson")
COLORS = ("#0072b2", "#d55e00", "#009e73", "#9d3e89", "#c49900", "#5539a7",
          "#139bb7", "#7b501e", "#d35898", "#56626b", "#96ad37", "#1a3978")


def is_local(layer):
    if not isinstance(layer, QgsVectorLayer) or not layer.isValid():
        return False
    if layer.providerType() == "memory":
        return True
    if layer.providerType() != "ogr":
        return False
    uri = QgsProviderRegistry.instance().decodeUri("ogr", layer.source())
    path = str(uri.get("path", ""))
    return (not uri.get("vsiPrefix") and not path.startswith(("//", "\\", "/vsi"))
            and Path(path).suffix.lower() in (".geojson", ".gpkg", ".shp")
            and Path(path).is_file()
            and layer.storageType() in ("GeoJSON", "GPKG", "ESRI Shapefile"))


def read_plan(layer, visits, minutes, teams, hours):
    if not is_local(layer):
        raise PlanError("local")
    if layer.isEditable():
        raise PlanError("edit")
    if layer.wkbType() != Qgis.WkbType.Point:
        raise PlanError("geometry")
    crs = layer.crs()
    wgs84 = crs.authid() == "EPSG:4326"
    if not wgs84 and not (crs.isValid() and crs.type() == Qgis.CrsType.Projected
                          and crs.mapUnits() == Qgis.DistanceUnit.Meters):
        raise PlanError("crs")
    provider = layer.dataProvider()
    fields = provider.fields()
    indexes = [fields.indexFromName(field) for field in (visits, minutes)]
    if (visits == minutes or any(i < 0 or not fields.at(i).isNumeric()
                                 for i in indexes)):
        raise PlanError("fields")

    def read_rows():
        request = QgsFeatureRequest().setSubsetOfAttributes(indexes)
        for feature in provider.getFeatures(request):
            geom = feature.geometry()
            if geom.isEmpty() or geom.wkbType() != Qgis.WkbType.Point:
                raise PlanError("geometry", feature.id())
            point = geom.asPoint()
            yield Job(feature.id(), point.x(), point.y(),
                      feature[indexes[0]], feature[indexes[1]])

    territories = plan(read_rows(), teams, hours, wgs84)
    count = provider.featureCount()
    if count >= 0 and sum(len(t.jobs) for t in territories) != count:
        raise PlanError("count")
    return territories


def build_result(crs, territories, name, label):
    fields = QgsFields()
    types = QMetaType.Type
    for field, kind in (
        ("source_fid", types.LongLong), ("team", types.Int),
        ("visits_yr", types.Int), ("minutes", types.Int),
        ("job_min", types.LongLong), ("team_min", types.LongLong),
        ("budget_h", types.Int), ("spare_min", types.LongLong),
        ("over", types.Int),
    ):
        fields.append(QgsField(field, kind))
    layer = QgsMemoryProviderUtils.createMemoryLayer(
        name, fields, Qgis.WkbType.Point, crs, False)
    if not layer or not layer.isValid():
        raise PlanError("output")

    features = []
    categories = []
    for team in territories:
        overloaded = team.spare < 0
        marker = QgsMarkerSymbol.createSimple({
            "name": "triangle" if overloaded else "circle",
            "color": COLORS[team.number - 1], "size": "4.5",
            "outline_color": "#202020", "outline_width": "0.25",
        })
        categories.append(QgsRendererCategory(team.number, marker, label(team)))
        for job in team.jobs:
            feature = QgsFeature(fields)
            feature.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(job.x, job.y)))
            feature.setAttributes([
                job.fid, team.number, int(job.visits), int(job.minutes),
                job.workload, team.workload, team.capacity // 60,
                team.spare, int(overloaded),
            ])
            features.append(feature)
    ok, saved = layer.dataProvider().addFeatures(features)
    if not ok or len(saved) != len(features) or layer.featureCount() != len(features):
        raise PlanError("output")
    layer.updateExtents()
    layer.setRenderer(QgsCategorizedSymbolRenderer("team", categories))
    return layer

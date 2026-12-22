"""Integration tests with real PyQGIS, providers, renderers, widgets and Qt."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from qgis.core import (
    Qgis, QgsApplication, QgsFeature, QgsGeometry, QgsProject,
    QgsVectorFileWriter, QgsVectorLayer,
)

from dasta_service_territories.layers import SAMPLE, build_result, read_plan
from dasta_service_territories.plugin import PlannerDialog, team_label
from dasta_service_territories.planner import PlanError


def memory(geometry="Point", crs="EPSG:25832", rows=None):
    layer = QgsVectorLayer(
        f"{geometry}?crs={crs}&field=n:double&field=m:double&field=other:string(30)",
        "Example", "memory")
    if rows is None:
        rows = [("POINT(450000 5440000)", 4, 15), ("POINT(451000 5440000)", 2, 45)]
    for wkt, visits, minutes in rows:
        feature = QgsFeature(layer.fields())
        if wkt:
            feature.setGeometry(QgsGeometry.fromWkt(wkt))
        feature.setAttributes([visits, minutes, "do not copy"])
        if not layer.dataProvider().addFeature(feature):
            raise ValueError(f"Unable to create fixture {wkt}")
    layer.updateExtents()
    return layer


def snapshot(layer):
    return [(f.id(), f.geometry().asWkt(), f.attributes()) for f in layer.getFeatures()]


class QgisTests(unittest.TestCase):
    def tearDown(self):
        QgsProject.instance().clear()

    def rejected(self, key, layer, visits="n", minutes="m"):
        with self.assertRaises(PlanError) as error:
            read_plan(layer, visits, minutes, 1, 1)
        self.assertEqual(error.exception.key, key)
        return error.exception

    def test_geojson_sample_and_renderer(self):
        before = SAMPLE.read_bytes()
        src = QgsVectorLayer(str(SAMPLE), "test", "ogr")
        teams = read_plan(src, "visits_yr", "minutes", 2, 60)
        result = build_result(src.crs(), teams, "test", team_label)
        self.assertEqual(src.crs().authid(), "EPSG:4326")
        self.assertEqual(result.crs(), src.crs())
        self.assertEqual(result.providerType(), "memory")
        self.assertEqual(result.featureCount(), 6)
        attrs = list(result.getFeatures())
        self.assertEqual([f["job_min"] for f in attrs], [1440, 1440, 1080, 720, 1440, 1080])
        self.assertEqual([f["spare_min"] for f in attrs], [-360] * 3 + [360] * 3)
        self.assertEqual([f["over"] for f in attrs], [1] * 3 + [0] * 3)
        self.assertEqual(sum(f["job_min"] for f in attrs), 7200)
        self.assertEqual(result.renderer().classAttribute(), "team")
        markers = [cat.symbol().symbolLayer(0).properties()["name"]
                   for cat in result.renderer().categories()]
        self.assertEqual(markers, ["triangle", "circle"])
        self.assertEqual(SAMPLE.read_bytes(), before)

    def test_metric_projected_memory_source_preserved(self):
        source = memory()
        before = snapshot(source)
        source.selectByIds([before[0][0]])
        result = build_result(source.crs(), read_plan(source, "n", "m", 2, 1),
                              "output", team_label)
        self.assertEqual(result.crs(), source.crs())
        self.assertEqual(snapshot(source), before)
        self.assertEqual(source.selectedFeatureCount(), 1)
        self.assertNotIn("other", result.fields().names())
        self.assertEqual([(f["source_fid"], f.geometry().asWkt())
                          for f in result.getFeatures()],
                         [(fid, wkt) for fid, wkt, _ in before])

    def test_file_formats(self):
        with tempfile.TemporaryDirectory() as folder:
            for driver, suffix in (("GPKG", "gpkg"), ("ESRI Shapefile", "shp")):
                options = QgsVectorFileWriter.SaveVectorOptions()
                options.driverName = driver
                path = Path(folder) / ("sample." + suffix)
                code, *details = QgsVectorFileWriter.writeAsVectorFormatV3(
                    memory(), str(path), QgsProject.instance().transformContext(), options)
                self.assertEqual(code, QgsVectorFileWriter.NoError, details)
                before = path.read_bytes()
                src = QgsVectorLayer(str(path), "example", "ogr")
                team, = read_plan(src, "n", "m", 1, 3)
                self.assertEqual(team.workload, 150)
                del src
                self.assertEqual(path.read_bytes(), before)

    def test_missing_and_invalid_values(self):
        for v, m, key in ((None, 2, "visits"), (5, None, "minutes"),
                          (2.5, 1, "visits"), (1, 0, "minutes")):
            src = memory(rows=[("POINT(1 1)", v, m)])
            self.assertEqual(self.rejected(key, src).fid, next(src.getFeatures()).id())
        self.rejected("fields", memory(), "n", "n")
        self.rejected("fields", memory(), "missing", "m")
        self.rejected("fields", memory(), "n", "other")

    def test_no_unknown_crs_feet_or_other_degrees(self):
        for crs in ("EPSG:2263", "EPSG:4258", ""):
            self.rejected("crs", memory(crs=crs))

    def test_geometries_and_edit_mode(self):
        self.rejected("empty", memory(rows=[]))
        self.rejected("geometry", memory(rows=[(None, 4, 90)]))
        for kind in ("LineString", "MultiPoint", "PointZ", "PointM"):
            self.rejected("geometry", memory(geometry=kind, rows=[]))
        source = memory()
        source.startEditing()
        self.rejected("edit", source)
        self.assertTrue(source.isEditable())

    def test_duplicate_sites_64bit_minutes(self):
        source = memory(rows=[("POINT(1 1)", 100000, 1440)] * 16)
        teams = read_plan(source, "n", "m", 1, 10)
        result = build_result(source.crs(), teams, "output", team_label)
        self.assertEqual(result.featureCount(), 16)
        self.assertEqual(next(result.getFeatures())["team_min"], 2304000000)

    def test_real_dialog_switch_and_retry(self):
        src = memory()
        project = QgsProject.instance()
        project.addMapLayer(src)
        iface = Mock()
        iface.mainWindow.return_value = None
        iface.activeLayer.return_value = src
        dialog = PlannerDialog(iface)
        self.assertEqual(dialog.source.currentLayer(), src)
        self.assertEqual(dialog.visits.currentField(), "")
        dialog.submit.click()
        self.assertFalse(dialog.error.isHidden())
        self.assertEqual(len(project.mapLayers()), 1)
        dialog.visits.setField("n")
        dialog.minutes.setField("m")
        dialog.hours.setValue(1)
        dialog.submit.click()
        self.assertEqual(dialog.result(), 1, dialog.error.text())
        self.assertEqual(len(project.mapLayers()), 2)
        iface.messageBar().pushMessage.assert_called_once()
        warning = iface.messageBar().pushMessage.call_args.kwargs
        self.assertEqual(warning["level"], Qgis.MessageLevel.Warning)

    def test_failure_is_atomic(self):
        src = memory(rows=[("POINT(1 2)", 4, 8), ("POINT(2 2)", None, 60)])
        project = QgsProject.instance()
        project.addMapLayer(src)
        before = snapshot(src)
        iface = Mock()
        iface.mainWindow.return_value = None
        iface.activeLayer.return_value = src
        dialog = PlannerDialog(iface)
        dialog.visits.setField("n")
        dialog.minutes.setField("m")
        dialog.submit.click()
        self.assertIn("FID", dialog.error.text())
        self.assertEqual(snapshot(src), before)
        self.assertEqual(list(project.mapLayers()), [src.id()])
        dialog.source.setLayer(None)
        self.assertEqual(dialog.visits.currentField(), "visits_yr")
        self.assertEqual(dialog.minutes.currentField(), "minutes")


if __name__ == "__main__":
    app = QgsApplication([], False)
    app.setPrefixPath("/usr", True)
    app.initQgis()
    print(Qgis.QGIS_VERSION, flush=True)
    tests = unittest.main(verbosity=2, exit=False)
    app.exitQgis()
    raise SystemExit(0 if tests.result.wasSuccessful() else 1)

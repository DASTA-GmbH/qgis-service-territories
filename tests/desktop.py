"""For a disposable, offline QGIS test profile only. Run via desktop.sh."""
import os
from pathlib import Path
import traceback

import pyplugin_installer
import qgis.utils
from qgis.core import Qgis, QgsApplication, QgsProject, QgsSettings
from qgis.PyQt.QtCore import QTimer, Qt
from qgis.PyQt.QtWidgets import QApplication, QDockWidget

root = Path(os.environ["DSTA_TEST"])
log_file = root / "desktop.log"


def log(line):
    with log_file.open("a", encoding="utf-8") as handle:
        print(line, file=handle)


def check_dialog():
    dialog = QApplication.activeModalWidget()
    try:
        log(f"dialog = {dialog.windowTitle()}")
        assert dialog.windowTitle() == "DASTA Service Territories"
        log(f"sample = {dialog.source.currentText()} / {dialog.submit.text()}")
        assert dialog.submit.text() == ("Gebiete planen" if german else "Plan territories")
        dialog.grab().save(str(root / "dialog.png"))
        dialog.submit.click()
        assert dialog.result() == 1, dialog.error.text()
    except Exception:
        log(traceback.format_exc())
        if dialog:
            dialog.reject()


def finish():
    try:
        qgis.utils.iface.mainWindow().grab().save(str(root / "result.png"))
        assert qgis.utils.unloadPlugin(name)
        assert not qgis.utils.isPluginLoaded(name)
        log("unload = OK")
        log("PASS")
    except Exception:
        log(traceback.format_exc())
    QgsProject.instance().clear()
    QApplication.quit()


def check_install():
    try:
        language = QgsSettings().value("locale/userLocale", "") or QgsApplication.locale()
        qgis.utils.iface.mainWindow().resize(1220, 680)
        qgis.utils.iface.mainWindow().resizeDocks(
            [qgis.utils.iface.mainWindow().findChild(QDockWidget, 'Layers')],
            [400], Qt.Orientation.Horizontal)
        log(f"{Qgis.QGIS_VERSION} / locale = {language}")
        assert language.lower().startswith("de") == german
        assert not qgis.utils.isPluginLoaded(name)
        pyplugin_installer.instance().installFromZipFile(os.environ["DSTA_ZIP"])
        assert qgis.utils.isPluginLoaded(name)
        plugin = qgis.utils.plugins[name]
        log(f"installed via QGIS ZIP installer / action = {plugin.action.text()}")
        assert plugin.action.text() == ("Servicegebiete planen…" if german
                                        else "Plan service territories…")
        QTimer.singleShot(400, check_dialog)
        plugin.action.trigger()
        result, = QgsProject.instance().mapLayers().values()
        assert result.featureCount() == 6
        labels = [category.label() for category in result.renderer().categories()]
        log(f"{result.name()} / {labels}")
        assert "66 h" in labels[0] and "54 h" in labels[1]
        assert [f["spare_min"] for f in result.getFeatures()] == [-360] * 3 + [360] * 3
        qgis.utils.iface.setActiveLayer(result)
        qgis.utils.iface.zoomToActiveLayer()
        QTimer.singleShot(1200, finish)
    except Exception:
        log(traceback.format_exc())
        QApplication.quit()


name = "dasta_service_territories"
german = os.environ["DSTA_LANG"] == "de"
QTimer.singleShot(500, check_install)

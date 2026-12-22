# SPDX-License-Identifier: GPL-3.0-or-later
"""Vector menu and bilingual planning dialog for QGIS Desktop."""

from qgis.PyQt.QtGui import QAction
from qgis.PyQt.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QLabel, QSpinBox,
    QVBoxLayout,
)
from qgis.core import (
    Qgis, QgsApplication, QgsFieldProxyModel, QgsProject, QgsSettings, QgsVectorLayer,
)
from qgis.gui import QgsFieldComboBox, QgsMapLayerComboBox

from .layers import SAMPLE, build_result, is_local, read_plan
from .planner import MAX_TEAMS, PlanError

TITLE = "DASTA Service Territories"
ERRORS = {
    "local": ("Lokale GeoJSON-, GPKG-, SHP-Datei oder Speicherlayer wählen.",
              "Choose a local GeoJSON, GPKG, SHP or memory layer."),
    "edit": ("Zuerst den Bearbeitungsmodus beenden.",
             "Exit edit mode first."),
    "geometry": ("Ein gültiger, einzelner 2D-Punkt je Objekt ist erforderlich.",
                 "Each feature must contain one valid 2D point."),
    "crs": ("Projiziertes KBS in Metern oder EPSG:4326 erforderlich.",
            "Use a projected CRS in metres or EPSG:4326."),
    "coordinates": ("WGS 84 erfordert Länge ±180° und Breite bis ±80°.",
                    "WGS 84 requires longitude within ±180° and latitude within ±80°."),
    "extent": ("Über 6° Ausdehnung. Bitte ein regionales metrisches KBS verwenden.",
               "Extent exceeds 6°. Use a suitable local projected CRS in metres."),
    "fields": ("Zwei verschiedene numerische Quellfelder wählen.",
               "Choose two different numeric source fields."),
    "count": ("Unvollständige Daten. Quelle prüfen und neu laden.",
              "Incomplete read. Check and reload the source."),
    "empty": ("Der Layer ist leer.", "The layer is empty."),
    "teams": ("1 bis 12 Teams angeben.", "Enter 1 to 12 teams."),
    "hours": ("1 bis 100000 ganze Stunden angeben.", "Enter 1 to 100000 whole hours."),
    "sites": ("Es gibt weniger verschiedene Standorte als Teams.",
              "There are fewer distinct sites than teams."),
    "size": ("Höchstens 10000 Objekte je Lauf.", "At most 10000 features per run."),
    "duplicate": ("Doppelte Objekt-ID.", "Duplicate feature ID."),
    "visits": ("Einsätze pro Jahr müssen ganze Zahlen von 1 bis 100000 sein.",
               "Visits per year must be whole numbers from 1 to 100000."),
    "minutes": ("Minuten je Einsatz müssen ganze Zahlen von 1 bis 1440 sein.",
                "Minutes per visit must be whole numbers from 1 to 1440."),
    "output": ("Ergebnislayer konnte nicht angelegt werden.",
               "Could not create the result layer."),
    "unexpected": ("Berechnung fehlgeschlagen. Datenquelle und Felder prüfen.",
                   "Planning failed. Check the data source and fields."),
}


def tr(de, en):
    locale = QgsSettings().value("locale/userLocale", "") or QgsApplication.locale()
    return de if locale.lower().startswith("de") else en


def team_label(team):
    hours, minutes = divmod(team.workload, 60)
    status = ""
    if team.spare < 0:
        status = tr(" · überlastet", " · over capacity")
    return (f"Team {team.number} · {hours} h {minutes:02} min"
            f" / {team.capacity // 60} h{status}")


class PlannerDialog(QDialog):
    def __init__(self, iface):
        super().__init__(iface.mainWindow())
        self.iface = iface
        self.setWindowTitle(TITLE)
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        self.source = QgsMapLayerComboBox()
        self.source.setFilters(Qgis.LayerFilter.PointLayer)
        self.source.setAllowEmptyLayer(
            True, tr("Beispiel mit 6 Standorten", "Example with 6 sites"))
        self.source.setExceptedLayerList([
            layer for layer in QgsProject.instance().mapLayers().values()
            if not is_local(layer)
        ])
        self.sample = QgsVectorLayer(str(SAMPLE), "Example", "ogr")
        self.visits, self.minutes = QgsFieldComboBox(), QgsFieldComboBox()
        for field in (self.visits, self.minutes):
            field.setFilters(QgsFieldProxyModel.Filter.Numeric)
            field.setAllowEmptyFieldName(True)
        self.teams = QSpinBox()
        self.teams.setRange(1, MAX_TEAMS)
        self.teams.setValue(2)
        self.hours = QSpinBox()
        self.hours.setRange(1, 100000)
        self.hours.setValue(60)
        form = QFormLayout()
        form.addRow(tr("Punktlayer", "Point layer"), self.source)
        form.addRow(tr("Einsätze pro Jahr", "Visits per year"), self.visits)
        form.addRow(tr("Minuten je Einsatz", "Minutes per visit"), self.minutes)
        form.addRow(tr("Anzahl Teams", "Number of teams"), self.teams)
        form.addRow(tr("Jahresstunden je Team", "Annual hours per team"), self.hours)
        layout.addLayout(form)

        hint = QLabel(tr(
            "Alle Objekte im Layer, auch außerhalb der Auswahl. Nur Einsatzzeit. "
            "Fahrten und Pausen vorher von der Kapazität abziehen. "
            "Dreiecke markieren überlastete Teams.",
            "Uses all features in the layer, including unselected ones. "
            "Deduct travel and breaks from available hours first. "
            "Triangles mark teams over capacity."))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.hide()
        layout.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        cancel = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        cancel.setText(tr("Abbrechen", "Cancel"))
        self.submit = buttons.addButton(
            tr("Gebiete planen", "Plan territories"),
            QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.accepted.connect(self.calculate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        active = iface.activeLayer()
        eligible = (is_local(active) and active.wkbType() == Qgis.WkbType.Point)
        self.source.setLayer(active if eligible else None)
        self.source.layerChanged.connect(self.update_fields)
        self.update_fields(self.source.currentLayer())

    def update_fields(self, layer):
        self.error.hide()
        for box, name in ((self.visits, "visits_yr"), (self.minutes, "minutes")):
            box.setLayer(self.sample if layer is None else layer)
            box.setField(name if layer is None else "")
            box.setEnabled(layer is not None)

    def calculate(self):
        try:
            layer = self.source.currentLayer()
            if layer is None:
                layer = self.sample
            teams = read_plan(layer, self.visits.currentField(),
                              self.minutes.currentField(), self.teams.value(),
                              self.hours.value())
            prefix = tr("Beispiel", "Example") if layer is self.sample else layer.name()
            title = tr("Servicegebiete", "Service territories")
            name = f"{title} · {prefix} · {len(teams)} × {self.hours.value()} h"
            output = build_result(layer.crs(), teams, name, team_label)
            if not QgsProject.instance().addMapLayer(output):
                raise PlanError("output")
        except PlanError as error:
            message = tr(*ERRORS[error.key])
            if error.fid is not None:
                message = f"FID {error.fid} · {message}"
            self.error.setText(message)
            self.error.show()
            return
        except Exception:
            # Avoid displaying provider URIs or attribute data in error dialogs.
            self.error.setText(tr(*ERRORS["unexpected"]))
            self.error.show()
            return

        self.accept()
        overloaded = sum(team.spare < 0 for team in teams)
        count = len(teams)
        summary = tr(
            f"{overloaded} von {count} Teams überlastet. Layer ist temporär.",
            f"{overloaded} of {count} teams over capacity. Temporary layer.")
        level = Qgis.MessageLevel.Warning if overloaded else Qgis.MessageLevel.Info
        self.iface.messageBar().pushMessage(TITLE, summary, level=level, duration=12)


class Plugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None

    def initGui(self):
        self.action = QAction(tr("Servicegebiete planen…", "Plan service territories…"),
                              self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addPluginToVectorMenu(TITLE, self.action)

    def run(self):
        dialog = PlannerDialog(self.iface)
        dialog.exec()
        dialog.deleteLater()

    def unload(self):
        if self.action is not None:
            self.iface.removePluginVectorMenu(TITLE, self.action)
            self.action.deleteLater()
            self.action = None

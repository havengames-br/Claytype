import sys
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QSaveFile, QIODevice
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFontDatabase
from PySide6.QtWidgets import (QApplication, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QComboBox, QDoubleSpinBox, QLineEdit, QFileDialog,
    QMessageBox, QButtonGroup, QFrame, QScrollArea, QCheckBox)
from geometry import outline, design, printable_stamp, font_for
from preview import Preview

CSS = """
QWidget {font-size:14px;color:#332e29}
QFrame#panel, QScrollArea, QWidget#settings {background:#fffefa;border:none}
QLabel#title {font-family:Georgia,serif;font-size:27px;font-weight:bold}
QLabel#kicker {font-weight:bold;font-size:12px;color:#a4482b;letter-spacing:1.3px}
QLabel#muted {color:#706c65;font-size:13px}
QLabel#stats {font-weight:600;font-size:15px}
QLineEdit,QComboBox,QDoubleSpinBox,QPushButton {padding:7px 10px;border-radius:7px;
border:1px solid #dcd7ce;background:#fffefa;min-height:20px}
QComboBox:focus,QLineEdit:focus,QDoubleSpinBox:focus {border:1px solid #bc5433}
QPushButton {font-weight:600}
QPushButton:hover {background:#f7efe6}
QPushButton:checked {color:#a14123;background:#fbe7d9;border-color:#cc7855}
QPushButton#export {background:#ae4827;color:white;padding:11px 23px;border:none;font-size:15px}
QPushButton#export:hover {background:#933b1e}
QPushButton#export:disabled {background:#a9a298}
QPushButton#refresh {color:#a4482b;border:none;padding:2px}
QLineEdit#glyph {font-size:35px;min-height:56px;background:#faf7f1}
QFrame#line {background:#e9e4db}
QToolTip {background:white;color:#333;padding:4px}
"""


def logo():
    icon = QPixmap(128,128)
    icon.fill(Qt.transparent)
    p = QPainter(icon)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#af4928"))
    p.drawRoundedRect(0,0,128,128,30,30)
    p.setBrush(QColor("#fff4df"))
    p.drawEllipse(41,16,46,45)
    p.drawRect(52,45,24,27)
    p.drawRoundedRect(22,66,84,23,7,7)
    p.drawRoundedRect(25,97,78,8,4,4)
    p.end()
    return icon


def label(text, name=""):
    return QLabel(text, objectName=name)


def row(parent):
    layout = QHBoxLayout()
    layout.setSpacing(9)
    parent.addLayout(layout)
    return layout


def button(layout, title, action, name=""):
    b = QPushButton(title, objectName=name)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(action)
    layout.addWidget(b)
    return b


def choice(parent, a, b, action):
    group = QButtonGroup(parent)
    first = button(parent, a, action)
    second = button(parent, b, action)
    for item in (first, second):
        item.setCheckable(True)
        group.addButton(item)
    first.setChecked(True)
    return first, second


class Studio(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Claytype  /  Stamp Studio")
        self.setWindowIcon(QIcon(logo()))
        self.resize(1090, 830)
        self.setMinimumSize(810, 540)
        self.setStyleSheet(CSS)
        self.timer = QTimer(self, singleShot=True, interval=90)
        self.timer.timeout.connect(self.build)
        root = QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        root.setSpacing(0)
        def bar(parent):
            frame = QFrame(objectName="panel")
            parent.addWidget(frame)
            line = QHBoxLayout(frame)
            line.setContentsMargins(24,14,24,14)
            line.setSpacing(13)
            return line

        top = bar(root)
        badge = QLabel()
        badge.setPixmap(logo().scaled(39,39,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        top.addWidget(badge)
        top.addWidget(label("Claytype", "title"))
        top.addWidget(label("  /   Stamp Studio", "muted"))
        top.addStretch()
        self.export = button(top,"Export STL  ↓",self.save,"export")
        root.addWidget(QFrame(objectName="line", maximumHeight=1, minimumHeight=1))
        body = row(root)
        body.setSpacing(0)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setFixedWidth(332)
        settings = QWidget(objectName="settings")
        scroll.setWidget(settings)
        body.addWidget(scroll)
        side = QVBoxLayout(settings)
        side.setContentsMargins(23,18,23,20)
        side.setSpacing(10)
        head = row(side)
        head.addWidget(label("01   LETTERING","kicker"))
        head.addStretch()
        self.refresh = button(head,"↻  Refresh fonts",self.reload,"refresh")
        self.text = QLineEdit("R", objectName="glyph", maxLength=24,
                              alignment=Qt.AlignCenter, placeholderText="Type here")
        self.text.textChanged.connect(self.schedule)
        side.addWidget(self.text)
        self.fonts = QComboBox(editable=True)
        self.fonts.setInsertPolicy(QComboBox.NoInsert)
        self.fonts.completer().setFilterMode(Qt.MatchContains)
        self.fonts.currentTextChanged.connect(self.styles)
        self.faces = QComboBox()
        self.faces.currentTextChanged.connect(self.schedule)
        self.count = label("Font","muted")
        side.addWidget(self.count)
        side.addWidget(self.fonts)
        side.addWidget(self.faces)
        side.addSpacing(7)
        side.addWidget(label("02   STAMP BODY","kicker"))
        self.round, self.square = choice(row(side),"Round","Square",self.schedule)

        def measure(name, default, lo, hi, step, tip):
            line = row(side)
            caption = label(name)
            caption.setToolTip(tip)
            line.addWidget(caption)
            box = QDoubleSpinBox()
            box.setDecimals(1)
            box.setRange(lo,hi)
            box.setSingleStep(step)
            box.setValue(default)
            box.setSuffix(" mm")
            box.setFixedWidth(138)
            box.setToolTip(tip)
            box.valueChanged.connect(self.schedule)
            line.addWidget(box)
            return box
        self.size = measure("Mark size",24,2,150,1,"Longest side of the entire design")
        self.stroke = measure("Added stroke",0,0,4,.1,"Thicken fine lines, then refit to size. Check small openings.")
        self.margin = measure("Edge clearance",3,1,20,.5,"Space around the outermost point")
        self.base = measure("Base thickness",8,2,60,1,"Thickness of the flat grip below the lettering")
        self.depth = measure("Relief depth",3,.5,12,.5,"Height above the stamp base")
        self.handle = QCheckBox("Add handle")
        side.addWidget(self.handle)
        self.length = measure("Handle height",32,12,80,1,"Tapered grip on the back of the stamp")
        self.length.setEnabled(False)
        self.handle.toggled.connect(self.length.setEnabled)
        self.handle.toggled.connect(self.schedule)
        note = label("Print flat side down. Check fine strokes and gaps in your slicer.","muted")
        note.setWordWrap(True)
        side.addWidget(note)
        side.addStretch()

        stage = QVBoxLayout()
        body.addLayout(stage,1)
        stage.setSpacing(0)
        controls = bar(stage)
        self.stamp,self.proof = choice(controls,"3D stamp","Clay impression",self.mode)
        controls.addStretch()
        self.view = Preview()
        button(controls,"Reset view",self.view.reset)
        stage.addWidget(self.view,1)
        bottom = bar(stage)
        info = QVBoxLayout()
        bottom.addLayout(info)
        self.stats = label("","stats")
        self.help = label("","muted")
        info.addWidget(self.stats)
        info.addWidget(self.help)
        self.reload()
        self.text.selectAll()
        self.text.setFocus()

    def reload(self):
        family = self.fonts.currentText() or "Georgia"
        families = [f for f in QFontDatabase.families() if QFontDatabase.isSmoothlyScalable(f)]
        self.fonts.blockSignals(True)
        self.fonts.clear()
        self.fonts.addItems(families)
        if family in families:
            self.fonts.setCurrentText(family)
        self.fonts.blockSignals(False)
        self.count.setText(f"Typeface   ·   {len(families)} installed families")
        self.styles()
        self.build()

    def styles(self):
        family = self.fonts.currentText()
        previous = self.faces.currentText() or "Bold"
        self.faces.clear()
        if self.fonts.findText(family) >= 0:
            self.faces.addItems(QFontDatabase.styles(family))
            self.faces.setCurrentText(previous)
        self.schedule()

    def schedule(self):
        self.export.setEnabled(False)
        self.timer.start()

    def mode(self):
        self.view.proof = self.proof.isChecked()
        self.view.reset()
        self.update_help()

    def update_help(self):
        self.help.setText("Impression preview   ·   STL always exports the mirrored stamp"
                          if self.view.proof else "Mirrored for stamping   ·   Drag to rotate   ·   Scroll to zoom")

    def build(self):
        self.timer.stop()
        self.view.error = ""
        self.data = None
        try:
            family, style = self.fonts.currentText(), self.faces.currentText()
            if not style:
                raise ValueError("Select an installed typeface.")
            font = font_for(family, style)
            font.setPixelSize(35)
            self.text.setFont(font)
            art = outline(self.text.text(), family, style)
            pad, mark = design(art, self.size.value(), self.stroke.value(),
                               self.margin.value(), self.round.isChecked())
            height, depth = self.base.value(), self.depth.value()
            grip = self.length.value() if self.handle.isChecked() else 0
            mark, self.data = printable_stamp(pad, mark, height, depth, grip)
            self.view.handle = grip
            self.view.scene = pad, mark, height, depth
            dim = pad.bounds()[2]*2
            width = f"Ø {dim:.1f}" if self.round.isChecked() else f"{dim:.1f} × {dim:.1f}"
            self.stats.setText(f"{width} mm    /    {height+depth+grip:.1f} mm tall")
        except Exception as exc:
            self.view.error = str(exc) if isinstance(exc, ValueError) else "Unsupported outline. Try another typeface."
            self.stats.setText("Waiting for a printable design")
        self.export.setEnabled(bool(self.data))
        self.view.update()
        if not self.help.text() or self.help.text().startswith("Saved"):
            self.update_help()

    def save(self):
        if not self.data:
            return
        name = "".join(c for c in self.text.text() if c.isalnum()) or "symbol"
        if self.handle.isChecked():
            name += "-handle"
        filename, _ = QFileDialog.getSaveFileName(self, "Export stamp", f"Claytype-{name}.stl",
                                                   "Stereolithography (*.stl)")
        if filename:
            target = QSaveFile(filename)
            if not target.open(QIODevice.WriteOnly) or target.write(self.data) != len(self.data) or not target.commit():
                QMessageBox.warning(self,"Export failed",target.errorString())
            else:
                self.help.setText("Saved   ·   " + Path(filename).name[:45])


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    studio = Studio()
    app.fontDatabaseChanged.connect(studio.reload)
    studio.show()
    sys.exit(app.exec())

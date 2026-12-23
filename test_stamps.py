from collections import Counter
from pathlib import Path
import tempfile
from unittest.mock import patch
import numpy as np
from claytype import QApplication, Studio, QFileDialog
from geometry import outline, fit

app = QApplication([])
s = Studio()


def check(data, size, height):
    n = int.from_bytes(data[80:84], "little")
    assert len(data) == 84 + 50*n
    faces = np.ndarray((n,3,3), dtype="<f4", buffer=data, offset=96, strides=(50,12,4))
    edges = Counter()
    for tri in faces:
        a,b,c = map(tuple, tri)
        edges.update([(a,b),(b,c),(c,a)])
    assert all(count == 1 and edges[b,a] == 1 for (a,b),count in edges.items())
    assert np.allclose(faces.min(axis=(0,1)), [-size/2,-size/2,0])
    assert np.allclose(faces.max(axis=(0,1)), [size/2,size/2,height])
    a,b,c = faces.transpose(1,0,2)
    assert (np.cross(a,b)*c).sum() > 0
    return faces


with tempfile.TemporaryDirectory() as folder:
    for i, text in enumerate(["R","B","i","é","8","&","AB","Ω","@","%"]):
        s.text.setText(text)
        (s.round if i%2 == 0 else s.square).click()
        s.stroke.setValue(.4 if i%2 else 0)
        s.build()
        assert s.export.isEnabled(), (text, s.view.error)
        base,face,h,d = s.view.scene
        file = Path(folder)/"test.stl"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(file),"")):
            s.export.click()
        triangles = check(file.read_bytes(),base.bounds()[2]*2,h+d)
        if i == 0:
            art = fit(outline(text,s.fonts.currentText(),s.faces.currentText()),24).simplify(.006)
            original = np.concatenate(art.to_polygons())
            top = triangles[triangles[:,:,2] == h+d][:,:2]
            assert all(np.min(np.linalg.norm(top - [-x,y], axis=1)) < .001 for x,y in original)
            assert any(np.min(np.linalg.norm(top - [x,y], axis=1)) > 1 for x,y in original)
        print(text.encode("ascii","replace"),len(triangles))
    for text in ["", " ", chr(0x10ffff)]:
        s.text.setText(text)
        s.build()
        assert not s.export.isEnabled() and not s.data
print("PASS")

s.text.setText("R")
s.stroke.setValue(0)
for shape in (s.round, s.square):
    shape.click()
    for size in (2,24,66.2,150):
        s.size.setValue(size)
        s.handle.setChecked(False)
        s.build()
        flat = s.data
        s.handle.setChecked(True)
        for length in (12, 32, 42, 80):
            s.length.setValue(length)
            s.build()
            assert s.data, (shape.text(), size, length, s.view.error)
            base, face, h, d = s.view.scene
            tris = check(s.data, base.bounds()[2]*2, h+d+length)
            assert s.view.handle == length
        s.handle.setChecked(False)
        s.build()
        assert flat == s.data
print("Handle checks passed")

# Pixel outlines may have disconnected parts that touch at one vertex.
from geometry import Section, printable_stamp
pixel = Section.square((2,2)) + Section.square((2,2)).translate((-2,-2))
pad = Section.square((10,10), True)
fixed, data = printable_stamp(pad, pixel, 8, 3)
check(data, 10, 11)
assert abs(fixed.area()-pixel.area()) < .001

if s.fonts.findText("RuneScape UF") >= 0:
    s.fonts.setCurrentText("RuneScape UF")
    s.size.setValue(24)
    s.stroke.setValue(0)
    for shape, grip in [(s.round, False), (s.square, True)]:
        shape.click()
        s.handle.setChecked(grip)
        s.length.setValue(32)
        for text in [chr(i) for i in range(33,127) if i != 96] + ["RuneScape","abc","Haven"]:
            s.text.setText(text)
            s.build()
            assert s.data, (text, s.view.error)
            base,face,h,d = s.view.scene
            check(s.data,base.bounds()[2]*2,h+d+s.view.handle)
    print("RuneScape UF passed")

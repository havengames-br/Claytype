"""Outline shaping and solid construction. All model coordinates are millimetres."""
import numpy as np
from manifold3d import CrossSection as Section, FillRule, Error, JoinType
from PySide6.QtGui import QFontDatabase, QFont, QTextLayout, QTransform


def font_for(family, style):
    font = QFontDatabase.font(family, style, 36)
    font.setStyleStrategy(QFont.NoFontMerging)
    font.setHintingPreference(QFont.PreferNoHinting)
    return font


def outline(text, family, style):
    if not text.strip():
        raise ValueError("Type a character to begin.")
    font = font_for(family, style)
    font.setPixelSize(512)
    layout = QTextLayout(text, font)
    layout.beginLayout()
    layout.createLine()
    layout.endLayout()
    mark = Section()
    for run in layout.glyphRuns():
        raw = run.rawFont()
        for glyph, pos in zip(run.glyphIndexes(), run.positions()):
            if glyph == 0:
                raise ValueError("Missing character. Try another font.")
            path = raw.pathForGlyph(glyph)
            if path.isEmpty():
                if glyph in raw.glyphIndexesForString(" "):
                    continue
                raise ValueError("No vector outline. Try another character.")
            # Convert Qt's downward y to the print bed's upward y.
            paths = path.translated(pos).toSubpathPolygons(QTransform.fromScale(4, -4))
            loops = [[(p.x(), p.y()) for p in poly] for poly in paths if len(poly) >= 3]
            mark += Section(loops, FillRule.NonZero)
    if mark.is_empty():
        raise ValueError("This font has no printable outline here.")
    return mark


def fit(mark, size):
    x, y, X, Y = mark.bounds()
    return mark.translate((-(x+X)/2, -(y+Y)/2)).scale((size/max(X-x, Y-y),)*2)


def design(mark, size, bold, margin, rounded):
    art = fit(mark, size).simplify(.006)
    if bold:
        art = fit(art.offset(bold/2, circular_segments=24), size).simplify(.004)
    if rounded:
        radius = max(np.linalg.norm(p, axis=1).max() for p in art.to_polygons())
        base = Section.circle(radius + margin, 192)
    else:
        base = Section.square((size+2*margin,)*2, True)
    return base, art.mirror((1., 0.))


def grip_profile(base, length):
    """Height and scale of each grip ring. Limit the flare even at square corners."""
    radius = np.linalg.norm(base.to_polygons()[0], axis=1).max()
    neck = max(.46, 1 - .4*length/radius)
    foot = min(1., max(.82, neck+.04))
    return [(0, foot), (.10*length, foot), (.32*length, neck),
            (.55*length, neck), (length, 1.)]


def solid(base, face, thickness, depth, handle=0):
    # Overlap the two extrusions so disconnected dots and counters join the pad.
    if handle:
        # Warp a single extrusion so every ring shares vertices with its neighbours.
        profile = np.array(grip_profile(base, handle) + [(handle+thickness, 1.)])
        def shape(vertices):
            levels = profile[np.rint(vertices[:, 2]).astype(int)]
            return np.column_stack((vertices[:, :2]*levels[:, 1:2], levels[:, 0]))
        pad = base.extrude(len(profile)-1, n_divisions=len(profile)-2).warp_batch(shape)
    else:
        pad = base.extrude(thickness)
    raised = face.extrude(depth+.25).translate((0, 0, handle+thickness-.25))
    model = pad + raised
    if model.status() != Error.NoError or model.is_empty() or len(model.decompose()) != 1:
        raise ValueError("Could not join this shape. Try changing the stroke.")
    return model


class MeshPrecisionError(ValueError):
    pass


def printable_stamp(base, face, thickness, depth, handle=0):
    """Keep exact contours where possible. Repair only at STL precision failures."""
    model = solid(base, face, thickness, depth, handle)
    try:
        return face, binary_stl(model)
    except MeshPrecisionError:
        pass
    # Re-triangulate slivers which disappear when converting to 32-bit STL.
    try:
        return face, binary_stl(model.simplify(.0001))
    except MeshPrecisionError:
        pass
    # Pixel fonts may touch only at a corner. Close those contacts with a
    # microscopic fillet, preserving the straight segments and design extents.
    for radius in (.015, .03):
        fixed = face.offset(radius, JoinType.Miter).offset(
            -radius, circular_segments=8).simplify(.001)
        if fixed.is_empty() or abs(fixed.area()-face.area()) > .01*face.area():
            continue
        repaired = solid(base, fixed, thickness, depth, handle)
        try:
            return fixed, binary_stl(repaired.simplify(.0001))
        except MeshPrecisionError:
            continue
    raise ValueError("Could not separate fine details. Try a larger mark.")


def binary_stl(model):
    mesh = model.to_mesh()
    triangles = mesh.vert_properties[mesh.tri_verts, :3]
    a, b, c = triangles.transpose(1, 0, 2).astype(float)
    normals = np.cross(b-a, c-a)
    lengths = np.linalg.norm(normals, axis=1)
    if not np.all(lengths > 0):
        raise MeshPrecisionError("Collapsed triangle")
    # STL has no vertex indices. Check for separate vertices that become
    # identical in the file, including vertical seams at pixel corners.
    vertices = mesh.vert_properties[:, :3]
    if len(np.unique(vertices, axis=0)) != len(vertices):
        raise MeshPrecisionError("Coincident vertices")
    records = np.zeros(len(a), dtype=[("n","<f4",3), ("v","<f4",(3,3)), ("attr","<u2")])
    records["n"] = normals / lengths[:, None]
    records["v"] = triangles
    return b"Claytype | millimetres".ljust(80) + len(a).to_bytes(4, "little") + records.tobytes()

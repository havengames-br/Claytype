"""Orthographic view drawn from the same contours used by the STL."""
import math
from geometry import grip_profile
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath,
                           QPen, QPolygonF)
from PySide6.QtWidgets import QWidget


class Preview(QWidget):
    handle = 0
    scene = None
    proof = False
    error = ""

    def __init__(self):
        super().__init__()
        self.reset()
        self.setCursor(Qt.OpenHandCursor)

    def reset(self):
        self.angle, self.pitch, self.zoom = -.24, .78, 1
        self.update()

    def mousePressEvent(self, event):
        self.start = event.position()
        self.setCursor(Qt.ClosedHandCursor)

    def mouseReleaseEvent(self, event):
        self.setCursor(Qt.OpenHandCursor)

    def mouseMoveEvent(self, event):
        if event.buttons() and not self.proof:
            delta = event.position() - self.start
            self.start = event.position()
            self.angle += delta.x()*.009
            self.pitch = min(1.57, max(.12, self.pitch+delta.y()*.008))
            self.update()

    def wheelEvent(self, event):
        self.zoom = max(.4, min(3, self.zoom*1.12**(event.angleDelta().y()/120)))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            self.draw(p)
        finally:
            p.end()

    def draw(self, p):
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#f3f1eb"))
        p.setPen(QPen(QColor("#dcd9d0"), 1.6))
        for x in range(0, w, 22):
            for y in range(0, h, 22):
                p.drawPoint(x, y)
        if self.error or not self.scene:
            p.setPen(QColor("#914228"))
            p.drawText(self.rect(), Qt.AlignCenter, self.error)
            return
        base, face, height, depth = self.scene
        width = base.bounds()[2]*2
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(w/2, h/2)
        if self.proof:
            scale = min(w, h)*.72/width*self.zoom
            view = QPainterPath()
            view.addRoundedRect(QRectF(-width*.56*scale, -width*.56*scale,
                                       width*1.12*scale, width*1.12*scale), 35, 35)
            p.fillPath(view, QColor("#e1ab82"))
            stamp = QPainterPath()
            for loop in face.to_polygons():
                stamp.addPolygon(QPolygonF([QPointF(-x*scale, -y*scale) for x,y in loop]))
                stamp.closeSubpath()
            p.fillPath(stamp.translated(1, 2), QColor("#f7cb9e"))
            p.fillPath(stamp, QColor("#83472f"))
            p.setClipPath(stamp)
            p.fillPath(stamp.translated(2, 4), QColor("#ae6546"))
            return

        cs, sn = math.cos(self.angle), math.sin(self.angle)
        rise, tilt = math.sin(self.pitch), math.cos(self.pitch)
        total = height+depth+self.handle
        extent = max(abs(x*cs-y*sn) for loop in base.to_polygons() for x,y in loop)*2
        scale = min(w*.71/extent, h*.73/(extent*rise+total*tilt))*self.zoom
        p.translate(0, total*scale*tilt/2)
        def project(section):
            return [[QPointF(scale*(x*cs-y*sn), -scale*rise*(x*sn+y*cs))
                     for x,y in contour] for contour in section.to_polygons()]

        def path(loops):
            result = QPainterPath()
            for loop in loops:
                result.addPolygon(QPolygonF(loop))
                result.closeSubpath()
            return result

        def shadow(shape, strength):
            for i in range(15, 0, -1):
                color = QColor(63, 30, 13, strength)
                cast = shape.translated(i*.55, i*.85)
                p.strokePath(cast, QPen(color, i*1.45, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.fillPath(cast, color)

        def layer(loops, thickness, light, dark):
            offset = QPointF(0, -scale*tilt*thickness)
            walls = []
            for loop in loops:
                for a,b in zip(loop, loop[1:]+loop[:1]):
                    dx, dy = b.x()-a.x(), (b.y()-a.y())/rise
                    if dx <= 0:
                        continue
                    shade = (dx*.46-dy*.85)/math.hypot(dx, dy)
                    color = QColor("#a14f33").lighter(int(86+shade*34))
                    walls.append((a.y()+b.y(), color, QPolygonF([a,b,b+offset,a+offset])))
            for _, color, poly in sorted(walls, key=lambda wall: wall[0]):
                p.setPen(QPen(color, .9))
                p.setBrush(color)
                p.drawPolygon(poly)
            p.translate(offset)
            top = path(loops)
            grad = QLinearGradient(top.boundingRect().topLeft(), top.boundingRect().bottomRight())
            grad.setColorAt(0, QColor(light))
            grad.setColorAt(1, QColor(dark))
            p.fillPath(top, grad)
            p.strokePath(top, QPen(QColor("#ffce9c"), 1.05))
            return top

        pad, mark = project(base), project(face)
        if self.handle:
            rings = grip_profile(base, self.handle)
            shadow(path([[v*rings[0][1] for v in pad[0]]]), 4)
            for (z, start), (end, finish) in zip(rings, rings[1:]):
                lift = QPointF(0, -(end-z)*scale*tilt)
                for a,b in zip(pad[0], pad[0][1:]+pad[0][:1]):
                    dx, dy = b.x()-a.x(), (b.y()-a.y())/rise
                    # Cull the far walls of each tapered section.
                    edge = a*(finish-start)+lift
                    if dx*edge.y()-dy*rise*edge.x() >= 0:
                        continue
                    shade = (dx*.46-dy*.85)/math.hypot(dx,dy)
                    color = QColor("#ae5737").lighter(int(92+shade*32+(start-finish)*48))
                    p.setPen(QPen(color,.9))
                    p.setBrush(color)
                    p.drawPolygon(QPolygonF([a*start,b*start,b*finish+lift,a*finish+lift]))
                p.translate(lift)
                p.fillPath(path([[v*finish for v in pad[0]]]), QColor("#b46040"))
        else:
            shadow(path(pad), 4)
        surface = layer(pad, height, "#edaa7d", "#cd7149")
        p.save()
        p.setClipPath(surface)
        shadow(path(mark), 8)
        p.restore()
        layer(mark, depth, "#ffd5a4", "#ee9b66")

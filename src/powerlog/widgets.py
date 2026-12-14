from __future__ import annotations

import bisect
import math
from datetime import date, datetime

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QSizePolicy,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from powerlog.storage import DayTotal, day_bounds

BG = "#E8EBE3"
CARD = "#F7F8F3"
INK = "#1E2922"
TEXT_2 = "#5F6B63"
TEXT_3 = "#9AA39C"
LINE = "#E1E5DC"
BASELINE = "#D3D9CF"
MOSS = "#3D5A47"
MOSS_HOVER = "#33503D"
MOSS_2 = "#8DA491"
MOSS_3 = "#CBD6CB"
SAND = "#C9995A"
SAND_SOFT = "#F1E5D2"
TRACK = "#ECEFE8"
PILL_BG = "#EAEEE6"
SEG_BG = "#EEF1EA"
TICK_EMPTY = "#D6DCD2"
DIAL_RING = "#E4E8E0"
ON_MOSS = "#F1F4EE"
BREATH = "#BFD8C3"

# Compatibility aliases used across modules.
ACCENT = MOSS
MUTED = TEXT_2
TERTIARY = TEXT_3
PAPER = CARD
STONE = MOSS_3
SURFACE = BG

_DISPLAY_FAMILY: str | None = None


def display_family() -> str:
    global _DISPLAY_FAMILY
    if _DISPLAY_FAMILY is None:
        available = set(QFontDatabase.families())
        for candidate in (
            "Segoe UI Variable Display",
            "Segoe UI Variable Text",
            "Segoe UI",
        ):
            if candidate in available:
                _DISPLAY_FAMILY = candidate
                break
        else:
            _DISPLAY_FAMILY = ""
    return _DISPLAY_FAMILY


def font(size: int, family: str = "", weight=QFont.Weight.Normal) -> QFont:
    result = QFont(family) if family else QFont(QApplication.font())
    result.setPixelSize(size)
    result.setWeight(weight)
    return result


def display_font(
    size: int,
    weight=QFont.Weight.Light,
    letter_spacing: float = 0.0,
) -> QFont:
    result = font(size, display_family(), weight)
    if letter_spacing:
        result.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, letter_spacing)
    return result


def draw_icon(p: QPainter, kind: str, color: str, rect: QRectF):
    p.save()
    p.translate(rect.topLeft())
    p.scale(rect.width() / 24, rect.height() / 24)
    if kind == "power":
        # Two-tone conic ring brand mark (75% moss, 25% sand).
        ring = QRectF(3.5, 3.5, 17, 17)
        moss_pen = QPen(QColor(color), 5.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap)
        sand_pen = QPen(QColor(SAND), 5.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(moss_pen)
        p.drawArc(ring, 90 * 16, -270 * 16)
        p.setPen(sand_pen)
        p.drawArc(ring, 180 * 16, -90 * 16)
        p.restore()
        return

    pen = QPen(
        QColor(color),
        1.6,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    if kind == "overview":
        for x, y in ((5, 14), (12, 5), (19, 10)):
            p.drawLine(QPointF(x, y), QPointF(x, 21))
    elif kind == "history":
        p.drawEllipse(QRectF(3, 3, 18, 18))
        p.drawLine(QPointF(12, 7), QPointF(12, 12))
        p.drawLine(QPointF(12, 12), QPointF(16, 14))
    elif kind == "settings":
        for y, x in ((6, 8), (12, 16), (18, 10)):
            p.drawLine(QPointF(3, y), QPointF(x - 2, y))
            p.drawLine(QPointF(x + 2, y), QPointF(21, y))
            p.drawEllipse(QPointF(x, y), 2, 2)
    elif kind == "pulse":
        path = QPainterPath(QPointF(2, 13))
        for x, y in ((7, 13), (10, 5), (14, 20), (17, 11), (22, 11)):
            path.lineTo(x, y)
        p.drawPath(path)
    elif kind == "coin":
        p.drawEllipse(QRectF(4, 3, 16, 6))
        p.drawArc(QRectF(4, 8, 16, 6), 180 * 16, 180 * 16)
        p.drawArc(QRectF(4, 13, 16, 6), 180 * 16, 180 * 16)
        p.drawLine(QPointF(4, 6), QPointF(4, 16))
        p.drawLine(QPointF(20, 6), QPointF(20, 16))
    p.restore()


def icon(kind: str, color: str = MOSS, size: int = 24) -> QIcon:
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    draw_icon(p, kind, color, QRectF(1, 1, size - 2, size - 2))
    p.end()
    return QIcon(pixmap)


class HaloDot(QWidget):
    """Crisp circular indicator with a soft translucent halo ring."""

    def __init__(self, color: str = MOSS, core_radius: float = 3.5, halo_alpha: int = 32):
        super().__init__()
        self._color = QColor(color)
        self._core_radius = core_radius
        self._halo_alpha = halo_alpha
        self.setFixedSize(15, 15)

    def set_color(self, color: str):
        new_color = QColor(color)
        if new_color != self._color:
            self._color = new_color
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = QPointF(self.width() / 2, self.height() / 2)
        halo = QColor(self._color)
        halo.setAlpha(self._halo_alpha)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(halo)
        p.drawEllipse(center, self._core_radius + 3.2, self._core_radius + 3.2)
        p.setBrush(self._color)
        p.drawEllipse(center, self._core_radius, self._core_radius)


def bucket_quarter_hours(day: date, points: list[tuple[float, float]]) -> list[float]:
    """Average sample watts into 96 fifteen-minute slots covering a local day."""
    lower, upper = day_bounds(day)
    sums = [0.0] * 96
    counts = [0] * 96
    for ts, watts in points:
        if ts < lower or ts >= upper:
            continue
        slot = min(95, max(0, int((ts - lower) // 900)))
        sums[slot] += watts
        counts[slot] += 1
    return [sums[i] / counts[i] if counts[i] else 0.0 for i in range(96)]


class PillLabel(QLabel):
    """QLabel with an antialiased capsule background."""

    def __init__(self, text: str = ""):
        super().__init__(text)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(61, 90, 71, 22))
        radius = self.height() / 2.0
        p.drawRoundedRect(self.rect(), radius, radius)
        p.end()
        super().paintEvent(event)


class PowerSundial(QWidget):
    """24-hour radial power sundial with centered daily total readout."""

    R0 = 128.0
    RMAX = 186.0

    def __init__(self):
        super().__init__()
        self.setMinimumSize(250, 250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.setAccessibleName("24小时日晷功率环，一圈代表一天")
        self.day = date.today()
        self.slots: list[float] = [0.0] * 96
        self.now_hour: float | None = None
        self.hover_slot: int | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.caption_label = QLabel("今日累计")
        self.caption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption_label.setObjectName("dial-caption")
        self.caption_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.energy_label = QLabel("—")
        self.energy_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.energy_label.setObjectName("dial-value")
        self.energy_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.unit_label = QLabel("kWh")
        self.unit_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.unit_label.setObjectName("dial-unit")
        self.unit_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.recorded_label = PillLabel("尚未开始记录")
        self.recorded_label.setObjectName("dial-pill")
        self.recorded_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout.addWidget(self.caption_label)
        layout.addWidget(self.energy_label)
        layout.addWidget(self.unit_label)
        layout.addSpacing(6)
        layout.addWidget(self.recorded_label, 0, Qt.AlignmentFlag.AlignHCenter)
        self._apply_scale_fonts()

    def sizeHint(self) -> QSize:
        return QSize(356, 356)

    def set_data(self, day: date, points: list[tuple[float, float]], now: datetime | None = None):
        self.day = day
        self.slots = bucket_quarter_hours(day, points)
        if now is not None:
            lower, upper = day_bounds(day)
            span = max(1.0, upper - lower)
            ratio = (now.timestamp() - lower) / span
            self.now_hour = min(24.0, max(0.0, ratio * 24.0)) if 0.0 <= ratio <= 1.0 else None
        else:
            self.now_hour = None
        self.hover_slot = None
        self.update()

    def _scale(self) -> float:
        return min(self.width(), self.height()) / 404.0

    def _apply_scale_fonts(self):
        s = max(0.55, self._scale())
        val_px = max(40, min(74, round(72 * s)))
        cap_px = max(10, min(12, round(12 * s)))
        unit_px = max(12, min(14, round(14 * s)))
        pill_px = max(10, min(12, round(11.5 * s)))
        self.energy_label.setStyleSheet(
            'font-family: "Segoe UI Light", "Segoe UI Variable Display", "Segoe UI", sans-serif; '
            f"font-size: {val_px}px; font-weight: 200; color: {INK}; border: none;"
        )
        self.caption_label.setStyleSheet(f"font-size: {cap_px}px; color: {TEXT_3}; border: none;")
        self.unit_label.setStyleSheet(f"font-size: {unit_px}px; color: {TEXT_2}; border: none;")
        self.recorded_label.setStyleSheet(
            f"font-size: {pill_px}px; color: {MOSS}; border: none; "
            "background: transparent; padding: 4px 12px;"
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_scale_fonts()

    def _spoke_color(self, ratio: float, current_hour: bool, active: bool) -> QColor:
        if not active:
            return QColor(TICK_EMPTY)
        if current_hour:
            return QColor(SAND)
        t = min(1.0, max(0.0, ratio))
        # Blend linearly from MOSS_3 (#CBD6CB) to MOSS (#3D5A47).
        r = round(203 - t * 142)
        g = round(214 - t * 124)
        b = round(203 - t * 132)
        return QColor(r, g, b)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        s = self._scale()
        r0 = self.R0 * s

        # Inner subtle guide ring.
        p.setPen(QPen(QColor(DIAL_RING), max(1.0, 1.0 * s)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), (self.R0 - 10.0) * s, (self.R0 - 10.0) * s)

        peak = max(self.slots, default=0.0)
        cur_hour = int(self.now_hour) if self.now_hour is not None else -1
        hover_hour = self.hover_slot // 4 if self.hover_slot is not None else None
        spoke_w = max(2.2, 4.2 * s)

        for idx, watts in enumerate(self.slots):
            h = idx // 4
            sub = idx % 4
            angle = ((idx + 0.5) / 96.0) * 2.0 * math.pi - math.pi / 2.0
            active = watts > 0 and peak > 0
            ratio = (watts / peak) if active else 0.0
            if active:
                length = (10.0 + ratio * (self.RMAX - self.R0 - 10.0)) * s
            else:
                length = 4.0 * s
            is_cur = (
                active
                and h == cur_hour
                and (self.now_hour is None or h + sub / 4.0 <= self.now_hour)
            )
            color = self._spoke_color(ratio, is_cur, active)
            if hover_hour is not None and h != hover_hour:
                color.setAlpha(95)
            pen = QPen(color, spoke_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            cos_a, sin_a = math.cos(angle), math.sin(angle)
            p.drawLine(
                QPointF(cx + cos_a * r0, cy + sin_a * r0),
                QPointF(cx + cos_a * (r0 + length), cy + sin_a * (r0 + length)),
            )

        # Cardinal hour labels inside the ring.
        p.setPen(QColor(TEXT_3))
        p.setFont(font(max(9, min(11, round(11 * s)))))
        label_r = (self.R0 - 25.0) * s
        for hour, text in ((0, "0"), (6, "6"), (12, "12"), (18, "18")):
            angle = (hour / 24.0) * 2.0 * math.pi - math.pi / 2.0
            lx = cx + math.cos(angle) * label_r
            ly = cy + math.sin(angle) * label_r
            p.drawText(QRectF(lx - 14, ly - 10, 28, 20), Qt.AlignmentFlag.AlignCenter, text)

        # Current-time dashed sand needle and indicator dot.
        if self.now_hour is not None:
            na = (self.now_hour / 24.0) * 2.0 * math.pi - math.pi / 2.0
            cos_n, sin_n = math.cos(na), math.sin(na)
            dash_pen = QPen(QColor(SAND), max(1.0, 1.2 * s))
            dash_pen.setDashPattern([2.0, 3.0])
            p.setPen(dash_pen)
            p.drawLine(
                QPointF(cx + cos_n * (self.R0 - 12.0) * s, cy + sin_n * (self.R0 - 12.0) * s),
                QPointF(cx + cos_n * (self.RMAX + 8.0) * s, cy + sin_n * (self.RMAX + 8.0) * s),
            )
            dot_r = max(3.5, 5.0 * s)
            p.setPen(QPen(QColor(CARD), max(1.8, 2.5 * s)))
            p.setBrush(QColor(SAND))
            p.drawEllipse(
                QPointF(cx + cos_n * (self.RMAX + 12.0) * s, cy + sin_n * (self.RMAX + 12.0) * s),
                dot_r,
                dot_r,
            )

    def _slot_at(self, pos: QPointF) -> int | None:
        s = self._scale()
        dx = pos.x() - self.width() / 2.0
        dy = pos.y() - self.height() / 2.0
        dist = math.hypot(dx, dy)
        if dist < (self.R0 - 14.0) * s or dist > (self.RMAX + 16.0) * s:
            return None
        angle = (math.atan2(dy, dx) + math.pi / 2.0) % (2.0 * math.pi)
        return min(95, int(angle / (2.0 * math.pi) * 96))

    def mouseMoveEvent(self, event):
        slot = self._slot_at(event.position())
        if slot != self.hover_slot:
            self.hover_slot = slot
            self.update()
        if slot is None:
            QToolTip.hideText()
            return
        h, m = divmod(slot * 15, 60)
        end_m = m + 15
        end_h = h + (1 if end_m == 60 else 0)
        end_m %= 60
        watts = self.slots[slot]
        detail = f"平均 {watts:.1f} W" if watts > 0 else "暂无采样"
        QToolTip.showText(
            event.globalPosition().toPoint(),
            f"{h:02}:{m:02} – {end_h:02}:{end_m:02} · {detail}",
            self,
        )

    def leaveEvent(self, event):
        if self.hover_slot is not None:
            self.hover_slot = None
            self.update()


class PowerChart(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(280, 170)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.setAccessibleName("功率变化图，单位瓦")
        self.day = date.today()
        self.points: list[tuple[float, float]] = []
        self.spans: set[tuple[float, float]] = set()
        self.hover_index: int | None = None

    def set_data(self, day: date, points, spans):
        self.day, self.points, self.spans = day, points, set(spans)
        self.hover_index = None
        self.update()

    def plot_rect(self):
        return QRectF(38, 18, max(1, self.width() - 62), max(1, self.height() - 44))

    def time_bounds(self):
        lower, upper = day_bounds(self.day)
        if not self.points:
            return lower, upper
        first = datetime.fromtimestamp(self.points[0][0])
        last = datetime.fromtimestamp(self.points[-1][0])
        start = first.replace(hour=first.hour // 2 * 2, minute=0, second=0, microsecond=0)
        end_hour = min(24, (last.hour // 2 + 1) * 2)
        end = (
            upper
            if end_hour == 24
            else last.replace(hour=end_hour, minute=0, second=0, microsecond=0).timestamp()
        )
        start = max(lower, min(start.timestamp(), end - 6 * 3600))
        return start, min(upper, max(end, start + 6 * 3600))

    def _line_path(self, points: list[QPointF]) -> QPainterPath:
        path = QPainterPath(points[0])
        # Match the piecewise linear interpolation used by energy integration.
        for point in points[1:]:
            path.lineTo(point)
        return path

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(font(11))
        area = self.plot_rect()
        peak = max((w for _, w in self.points), default=200)
        step = 10 ** math.floor(math.log10(max(peak, 10)))
        top = max(step * 2, math.ceil(peak * 1.18 / step) * step)
        if int(top) % 2 == 1:
            top += 1

        # Clean 3-tick horizontal grid (0, mid, top) matching d-sundial.
        for i in range(3):
            y = area.bottom() - i * area.height() / 2
            grid_color = BASELINE if i == 0 else LINE
            p.setPen(QPen(QColor(grid_color), 1.0))
            p.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            p.setPen(QColor(TEXT_3))
            p.drawText(
                QRectF(0, y - 8, area.left() - 8, 16),
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                f"{top * i / 2:.0f}",
            )

        lower, upper = self.time_bounds()
        count = 6
        p.setPen(QColor(TEXT_3))
        for index in range(count + 1):
            stamp = lower + (upper - lower) * index / count
            x = area.left() + (stamp - lower) / (upper - lower) * area.width()
            p.drawText(
                QRectF(x - 22, area.bottom() + 8, 44, 18),
                Qt.AlignmentFlag.AlignCenter,
                "24:00"
                if stamp == day_bounds(self.day)[1]
                else datetime.fromtimestamp(stamp).strftime("%H:%M"),
            )

        if not self.points:
            p.fillRect(area.adjusted(0, 0, 0, -1), QColor(CARD))
            p.setFont(font(13))
            p.setPen(QColor(TEXT_3))
            p.drawText(area, Qt.AlignmentFlag.AlignCenter, "等待第一条功率记录")
            return

        def position(ts, watts):
            return QPointF(
                area.left() + (ts - lower) / (upper - lower) * area.width(),
                area.bottom() - watts / top * area.height(),
            )

        groups: list[list[QPointF]] = []
        for i, (ts, watts) in enumerate(self.points):
            if i == 0 or (self.points[i - 1][0], ts) not in self.spans:
                groups.append([])
            groups[-1].append(position(ts, watts))

        p.save()
        p.setClipRect(area.adjusted(-3, -3, 3, 3))
        gradient = QLinearGradient(area.topLeft(), area.bottomLeft())
        gradient.setColorAt(0, QColor(61, 90, 71, 41))
        gradient.setColorAt(1, QColor(61, 90, 71, 0))
        for group in groups:
            path = self._line_path(group)
            if len(group) > 1:
                fill = QPainterPath(path)
                fill.lineTo(group[-1].x(), area.bottom())
                fill.lineTo(group[0].x(), area.bottom())
                fill.closeSubpath()
                p.fillPath(fill, gradient)
            p.setPen(
                QPen(
                    QColor(MOSS),
                    2.0,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
            )
            p.drawPath(path)
            if len(group) == 1:
                p.drawPoint(group[0])
        p.restore()

        index = self.hover_index if self.hover_index is not None else len(self.points) - 1
        ts, watts = self.points[index]
        point = position(ts, watts)

        if self.hover_index is not None:
            cursor_pen = QPen(QColor(MOSS_2), 1.0)
            cursor_pen.setDashPattern([2.0, 4.0])
            p.setPen(cursor_pen)
            p.drawLine(QPointF(point.x(), area.top()), QPointF(point.x(), area.bottom()))

        # Sand halo + dot matching d-sundial.
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(201, 153, 90, 46))
        p.drawEllipse(point, 10.5, 10.5)
        p.setPen(QPen(QColor(CARD), 2.5))
        p.setBrush(QColor(SAND))
        p.drawEllipse(point, 5.0, 5.0)

        # Dark pine floating tooltip pill.
        time_str = f"{datetime.fromtimestamp(ts):%H:%M}"
        watts_str = f"{watts:g} W"
        time_font = font(11)
        watts_font = font(11, weight=QFont.Weight.DemiBold)
        p.setFont(time_font)
        tw = p.fontMetrics().horizontalAdvance(time_str)
        p.setFont(watts_font)
        ww = p.fontMetrics().horizontalAdvance(watts_str)
        gap = 8
        width = tw + gap + ww + 20
        height = 26
        bx = min(max(point.x() - width / 2, area.left()), area.right() - width)
        by = max(2.0, point.y() - 42)
        bubble = QRectF(bx, by, width, height)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(INK))
        p.drawRoundedRect(bubble, 10, 10)
        dim_text = QColor(ON_MOSS)
        dim_text.setAlpha(155)
        p.setFont(time_font)
        p.setPen(dim_text)
        p.drawText(
            QRectF(bx + 10, by, tw, height),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            time_str,
        )
        p.setFont(watts_font)
        p.setPen(QColor(ON_MOSS))
        p.drawText(
            QRectF(bx + 10 + tw + gap, by, ww, height),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            watts_str,
        )

    def mouseMoveEvent(self, event):
        if not self.points:
            return
        area = self.plot_rect()
        lower, upper = self.time_bounds()
        target = lower + (event.position().x() - area.left()) / area.width() * (upper - lower)
        index = bisect.bisect_left(self.points, (target,))
        choices = [i for i in (index - 1, index) if 0 <= i < len(self.points)]
        self.hover_index = min(choices, key=lambda i: abs(self.points[i][0] - target))
        self.update()

    def leaveEvent(self, event):
        self.hover_index = None
        self.update()


class DailyBars(QWidget):
    day_clicked = Signal(object)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(200, 114)
        self.setMaximumHeight(140)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("每日耗电柱状图，点击查看当天详情")
        self.days: list[DayTotal] = []
        self.today = date.today()

    def set_data(self, days: list[DayTotal], today: date):
        self.days, self.today = days, today
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.days:
            return
        count = len(self.days)
        compact = count > 7
        top_pad = 8 if compact else 24
        bottom_pad = 24
        pill_h = max(36.0, min(72.0, self.height() - top_pad - bottom_pad))
        pill_top = top_pad + (self.height() - top_pad - bottom_pad - pill_h) / 2.0
        area = QRectF(4, pill_top, self.width() - 8, pill_h)
        maximum = max(max(day.kwh for day in self.days), 0.01)
        slot = area.width() / count
        width = min(14.0, slot * 0.62) if compact else min(56.0, slot * 0.68)
        radius = min(6.0, width / 2.0) if compact else min(14.0, width / 2.5)

        for i, day in enumerate(self.days):
            is_today = day.day == self.today
            x = area.left() + (i + 0.5) * slot
            track_rect = QRectF(x - width / 2, area.top(), width, area.height())
            track_path = QPainterPath()
            track_path.addRoundedRect(track_rect, radius, radius)

            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(PILL_BG))
            p.drawPath(track_path)

            if day.recorded_seconds:
                fill_h = max(radius, day.kwh / maximum * area.height())
                fill_rect = QRectF(
                    track_rect.left(),
                    track_rect.bottom() - fill_h,
                    width,
                    fill_h,
                )
                p.save()
                p.setClipPath(track_path)
                p.setBrush(QColor(MOSS if is_today else MOSS_3))
                p.drawRoundedRect(fill_rect, radius, radius)
                p.restore()

            if not compact:
                p.setFont(
                    display_font(
                        12,
                        QFont.Weight.DemiBold if is_today else QFont.Weight.Normal,
                    )
                )
                p.setPen(QColor(MOSS if is_today else TEXT_2))
                value = f"{day.kwh:.2f}" if day.recorded_seconds else "—"
                p.drawText(
                    QRectF(x - 28, area.top() - 22, 56, 18),
                    Qt.AlignmentFlag.AlignCenter,
                    value,
                )

            if not compact or i % 5 == 0 or i == count - 1:
                p.setFont(font(11))
                p.setPen(QColor(INK if is_today else TEXT_3))
                text = "今天" if is_today else str(day.day.day)
                p.drawText(
                    QRectF(x - 20, area.bottom() + 6, 40, 18),
                    Qt.AlignmentFlag.AlignCenter,
                    text,
                )

    def index_at(self, x: float):
        if not self.days:
            return None
        return max(0, min(len(self.days) - 1, int((x - 4) / (self.width() - 8) * len(self.days))))

    def mouseMoveEvent(self, event):
        index = self.index_at(event.position().x())
        if index is None:
            return
        day = self.days[index]
        value = f"{day.kwh:.3f} kWh · 已记录 {day.recorded_seconds / 3600:.1f} 小时"
        if not day.recorded_seconds:
            value = "暂无有效累计区间"
        QToolTip.showText(event.globalPosition().toPoint(), f"{day.day:%Y-%m-%d}\n{value}", self)

    def mousePressEvent(self, event):
        index = self.index_at(event.position().x())
        if index is not None and event.button() == Qt.MouseButton.LeftButton:
            self.day_clicked.emit(self.days[index].day)

from __future__ import annotations

import bisect
import math
from datetime import date, datetime, timedelta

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

# 5f-2 (Fog Stone) light-surface palette.
BG = "#EAE9E3"
CARD = "#F6F5F1"
CARD_BORDER = "#E0DED6"
INK = "#222823"
TEXT_2 = "#5F6962"
TEXT_3 = "#989F99"
LINE = "#E5E3DC"
BASELINE = "#D6D4CC"
MOSS = "#3D5A47"
MOSS_HOVER = "#33503D"
MOSS_2 = "#8DA491"
MOSS_3 = "#CDD5C9"
SAND = "#C9995A"
SAND_SOFT = "#F1E5D2"
TRACK = "#ECEBE5"
PILL_BG = "#EDECE6"
SEG_BG = "#EDECE6"
TICK_EMPTY = "#D6DCD2"
DIAL_RING = "#E4E8E0"
ON_MOSS = "#F1F4EE"
BREATH = "#BFD8C3"

# 5f-2 Fog Stone hero banner palette.
HERO_TOP = "#5A5854"
HERO_BOTTOM = "#514F4B"
HERO_INK = "#F0EEE9"
HERO_MOSS = "#CFD9CA"
HERO_MOSS_3 = "#818D7C"
HERO_SAND = "#DFC191"
HERO_SAND_NUM = "#E7CEA4"
HERO_MUTED_DOT = "#9C9A94"
TIP_BG = "#514F4B"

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

    def __init__(self, *, dark: bool = False, compact: bool = False):
        super().__init__()
        self.dark = dark
        self.compact = compact
        if compact:
            self.setFixedSize(196, 196)
        else:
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
        layout.setSpacing(2 if not compact else 4)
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

        if compact:
            self.caption_label.hide()
            self.recorded_label.hide()
            layout.addWidget(self.energy_label)
            layout.addWidget(self.unit_label)
        else:
            layout.addWidget(self.caption_label)
            layout.addWidget(self.energy_label)
            layout.addWidget(self.unit_label)
            layout.addSpacing(6)
            layout.addWidget(self.recorded_label, 0, Qt.AlignmentFlag.AlignHCenter)
        self._apply_scale_fonts()

    def sizeHint(self) -> QSize:
        return QSize(196, 196) if self.compact else QSize(356, 356)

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
        if self.compact:
            val_px = 38
            unit_px = 12
            ink = HERO_INK if self.dark else INK
            sub = "rgba(240, 238, 233, 163)" if self.dark else TEXT_2
            self.energy_label.setStyleSheet(
                'font-family: "Segoe UI Variable Display", "Segoe UI Light", '
                '"Segoe UI", sans-serif; '
                f"font-size: {val_px}px; font-weight: 300; color: {ink}; border: none;"
            )
            self.unit_label.setStyleSheet(f"font-size: {unit_px}px; color: {sub}; border: none;")
            return

        s = max(0.55, self._scale())
        val_px = max(40, min(74, round(72 * s)))
        cap_px = max(10, min(12, round(12 * s)))
        unit_px = max(12, min(14, round(14 * s)))
        pill_px = max(10, min(12, round(11.5 * s)))
        ink = HERO_INK if self.dark else INK
        sub = "rgba(240, 238, 233, 163)" if self.dark else TEXT_2
        cap = "rgba(240, 238, 233, 140)" if self.dark else TEXT_3
        self.energy_label.setStyleSheet(
            'font-family: "Segoe UI Variable Display", "Segoe UI Light", '
            '"Segoe UI", sans-serif; '
            f"font-size: {val_px}px; font-weight: 300; color: {ink}; border: none;"
        )
        self.caption_label.setStyleSheet(f"font-size: {cap_px}px; color: {cap}; border: none;")
        self.unit_label.setStyleSheet(f"font-size: {unit_px}px; color: {sub}; border: none;")
        self.recorded_label.setStyleSheet(
            f"font-size: {pill_px}px; color: {MOSS}; border: none; "
            "background: transparent; padding: 4px 12px;"
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_scale_fonts()

    def _spoke_color(self, ratio: float, current_hour: bool, active: bool) -> QColor:
        if not active:
            if self.dark:
                return QColor(240, 238, 233, 43)
            return QColor(TICK_EMPTY)
        if current_hour:
            return QColor(HERO_SAND if self.dark else SAND)
        t = min(1.0, max(0.0, ratio))
        if self.dark:
            # Blend from HERO_MOSS_3 (#818D7C) to HERO_MOSS (#CFD9CA).
            r = round(129 + t * 78)
            g = round(141 + t * 76)
            b = round(124 + t * 78)
            return QColor(r, g, b)
        # Blend linearly from MOSS_3 (#CDD5C9) to MOSS (#3D5A47).
        r = round(205 - t * 144)
        g = round(213 - t * 123)
        b = round(201 - t * 130)
        return QColor(r, g, b)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        s = self._scale()
        r0 = self.R0 * s

        # Inner subtle guide ring.
        ring_color = QColor(240, 238, 233, 31) if self.dark else QColor(DIAL_RING)
        p.setPen(QPen(ring_color, max(1.0, 1.0 * s)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), (self.R0 - 11.0) * s, (self.R0 - 11.0) * s)

        peak = max(self.slots, default=0.0)
        cur_hour = int(self.now_hour) if self.now_hour is not None else -1
        hover_hour = self.hover_slot // 4 if self.hover_slot is not None else None
        spoke_w = max(2.1, 4.2 * s)

        for idx, watts in enumerate(self.slots):
            h = idx // 4
            sub = idx % 4
            angle = ((idx + 0.5) / 96.0) * 2.0 * math.pi - math.pi / 2.0
            active = watts > 0 and peak > 0
            ratio = (watts / peak) if active else 0.0
            if active:
                length = (10.0 + ratio * (self.RMAX - self.R0 - 10.0)) * s
            else:
                length = 4.5 * s
            is_cur = (
                active
                and h == cur_hour
                and (self.now_hour is None or h + sub / 4.0 <= self.now_hour)
            )
            color = self._spoke_color(ratio, is_cur, active)
            if hover_hour is not None and h != hover_hour:
                color.setAlpha(round(color.alpha() * 0.38))
            pen = QPen(color, spoke_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            cos_a, sin_a = math.cos(angle), math.sin(angle)
            p.drawLine(
                QPointF(cx + cos_a * r0, cy + sin_a * r0),
                QPointF(cx + cos_a * (r0 + length), cy + sin_a * (r0 + length)),
            )

        if not self.compact:
            p.setPen(QColor(240, 238, 233, 140) if self.dark else QColor(TEXT_3))
            p.setFont(font(max(9, min(11, round(11 * s)))))
            label_r = (self.R0 - 25.0) * s
            for hour, text in ((0, "0"), (6, "6"), (12, "12"), (18, "18")):
                angle = (hour / 24.0) * 2.0 * math.pi - math.pi / 2.0
                lx = cx + math.cos(angle) * label_r
                ly = cy + math.sin(angle) * label_r
                p.drawText(QRectF(lx - 14, ly - 10, 28, 20), Qt.AlignmentFlag.AlignCenter, text)

        if self.now_hour is not None:
            na = (self.now_hour / 24.0) * 2.0 * math.pi - math.pi / 2.0
            cos_n, sin_n = math.cos(na), math.sin(na)
            sand_color = QColor(HERO_SAND if self.dark else SAND)
            if not self.compact:
                dash_pen = QPen(sand_color, max(1.0, 1.2 * s))
                dash_pen.setDashPattern([2.0, 3.0])
                p.setPen(dash_pen)
                p.drawLine(
                    QPointF(cx + cos_n * (self.R0 - 12.0) * s, cy + sin_n * (self.R0 - 12.0) * s),
                    QPointF(cx + cos_n * (self.RMAX + 8.0) * s, cy + sin_n * (self.RMAX + 8.0) * s),
                )
            dot_r = 3.5 if self.compact else max(3.5, 5.0 * s)
            ring_bg = QColor(HERO_TOP if self.dark else CARD)
            p.setPen(QPen(ring_bg, 1.5 if self.compact else max(1.8, 2.5 * s)))
            p.setBrush(sand_color)
            p.drawEllipse(
                QPointF(cx + cos_n * (self.RMAX + 10.0) * s, cy + sin_n * (self.RMAX + 10.0) * s),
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
        self.setMinimumSize(280, 150)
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
        return QRectF(38, 18, max(1, self.width() - 60), max(1, self.height() - 44))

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

    def _hour_ticks(self, lower: float, upper: float, width: float) -> list[tuple[float, str]]:
        """Whole-hour x-axis ticks aligned to clean hour multiples."""
        day_end = day_bounds(self.day)[1]
        span_hours = max(1.0, (upper - lower) / 3600.0)
        max_ticks = max(4, min(8, int(width // 110)))
        step = 6
        for candidate in (1, 2, 3, 4, 6):
            if span_hours / candidate <= max_ticks:
                step = candidate
                break

        first_dt = datetime.fromtimestamp(lower).replace(minute=0, second=0, microsecond=0)
        if first_dt.timestamp() < lower:
            first_dt += timedelta(hours=1)
        rem = first_dt.hour % step
        if rem:
            first_dt += timedelta(hours=step - rem)

        ticks: list[tuple[float, str]] = []
        cursor = first_dt
        while cursor.timestamp() <= upper + 1.0:
            ts = cursor.timestamp()
            if ts >= lower - 1.0:
                label = "24:00" if abs(ts - day_end) < 1.0 else cursor.strftime("%H:%M")
                ticks.append((ts, label))
            cursor += timedelta(hours=step)
        return ticks

    def _smooth_span(
        self,
        raw_span: list[tuple[float, float]],
        bucket_seconds: float,
    ) -> list[tuple[float, float]]:
        """Display-only time bucketing + light binomial smoothing for a continuous span.

        Energy integration remains piecewise linear on raw samples; this reduces
        high-frequency 1-minute jitter so real traces read cleanly like the demo.
        """
        if len(raw_span) <= 2:
            return list(raw_span)

        t0 = raw_span[0][0]
        t_last = raw_span[-1][0]
        if t_last - t0 <= bucket_seconds:
            return list(raw_span)

        buckets: list[tuple[float, float]] = []
        cur_idx = int(t0 // bucket_seconds)
        sum_t = 0.0
        sum_w = 0.0
        count = 0
        # Aggregate samples into fixed time buckets; keep exact span time bounds.
        for ts, watts in raw_span:
            idx = int(ts // bucket_seconds)
            if count and idx != cur_idx:
                buckets.append((sum_t / count, sum_w / count))
                sum_t = 0.0
                sum_w = 0.0
                count = 0
            cur_idx = idx
            sum_t += ts
            sum_w += watts
            count += 1
        if count:
            buckets.append((sum_t / count, sum_w / count))

        buckets[0] = (t0, buckets[0][1])
        buckets[-1] = (t_last, buckets[-1][1])

        if len(buckets) <= 2:
            return buckets

        # Single gentle [0.25, 0.5, 0.25] pass on interior points, keeping endpoints anchored.
        smoothed: list[tuple[float, float]] = [buckets[0]]
        for i in range(1, len(buckets) - 1):
            w_smooth = 0.25 * buckets[i - 1][1] + 0.5 * buckets[i][1] + 0.25 * buckets[i + 1][1]
            smoothed.append((buckets[i][0], w_smooth))
        smoothed.append(buckets[-1])
        return smoothed

    def _line_path(self, points: list[QPointF]) -> QPainterPath:
        """Fritsch-Carlson monotone cubic Hermite spline (C1 smooth, zero overshoot)."""
        path = QPainterPath(points[0])
        n = len(points)
        if n <= 1:
            return path
        if n == 2:
            path.lineTo(points[1])
            return path

        dx = [points[i + 1].x() - points[i].x() for i in range(n - 1)]
        slopes = [
            (points[i + 1].y() - points[i].y()) / dx[i] if dx[i] > 0 else 0.0 for i in range(n - 1)
        ]

        tangents = [0.0] * n
        tangents[0] = slopes[0]
        tangents[-1] = slopes[-1]
        for i in range(1, n - 1):
            if slopes[i - 1] * slopes[i] <= 0 or dx[i - 1] <= 0 or dx[i] <= 0:
                tangents[i] = 0.0
            else:
                w1 = 2.0 * dx[i] + dx[i - 1]
                w2 = dx[i] + 2.0 * dx[i - 1]
                tangents[i] = (w1 + w2) / (w1 / slopes[i - 1] + w2 / slopes[i])

        for i in range(n - 1):
            d = slopes[i]
            if d == 0.0:
                tangents[i] = 0.0
                tangents[i + 1] = 0.0
                continue
            alpha = tangents[i] / d
            beta = tangents[i + 1] / d
            if alpha < 0.0:
                tangents[i] = 0.0
                alpha = 0.0
            if beta < 0.0:
                tangents[i + 1] = 0.0
                beta = 0.0
            hypot = math.hypot(alpha, beta)
            if hypot > 3.0:
                scale = 3.0 / hypot
                tangents[i] = scale * alpha * d
                tangents[i + 1] = scale * beta * d

        for i in range(n - 1):
            if dx[i] <= 0:
                path.lineTo(points[i + 1])
                continue
            h = dx[i] / 3.0
            p1, p2 = points[i], points[i + 1]
            c1 = QPointF(p1.x() + h, p1.y() + tangents[i] * h)
            c2 = QPointF(p2.x() - h, p2.y() - tangents[i + 1] * h)
            path.cubicTo(c1, c2, p2)
        return path

    @staticmethod
    def _eval_display_watts(
        display_spans: list[list[tuple[float, float]]],
        ts: float,
        fallback: float,
    ) -> float:
        for span in display_spans:
            if not span:
                continue
            if span[0][0] <= ts <= span[-1][0]:
                if len(span) == 1:
                    return span[0][1]
                idx = bisect.bisect_left(span, (ts, -math.inf))
                if idx <= 0:
                    return span[0][1]
                if idx >= len(span):
                    return span[-1][1]
                t0, w0 = span[idx - 1]
                t1, w1 = span[idx]
                if t1 <= t0:
                    return w1
                return w0 + (w1 - w0) * (ts - t0) / (t1 - t0)
        return fallback

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(font(11))
        area = self.plot_rect()
        lower, upper = self.time_bounds()

        raw_groups: list[list[tuple[float, float]]] = []
        for i, item in enumerate(self.points):
            if i == 0 or (self.points[i - 1][0], item[0]) not in self.spans:
                raw_groups.append([])
            raw_groups[-1].append(item)

        bucket_seconds = max(180.0, (upper - lower) * 10.0 / max(area.width(), 1.0))
        display_spans = [self._smooth_span(group, bucket_seconds) for group in raw_groups]

        display_peak = max(
            (w for span in display_spans for _, w in span),
            default=200.0,
        )
        peak = max(display_peak, self.points[-1][1] if self.points else 200.0)
        step = 10 ** math.floor(math.log10(max(peak, 10)))
        top = max(step * 2, math.ceil(peak * 1.18 / step) * step)
        if int(top) % 2 == 1:
            top += 1

        # Clean 3-tick horizontal grid (0, mid, top).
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

        p.setPen(QColor(TEXT_3))
        for stamp, label_text in self._hour_ticks(lower, upper, area.width()):
            x = area.left() + (stamp - lower) / (upper - lower) * area.width()
            p.drawText(
                QRectF(x - 22, area.bottom() + 8, 44, 18),
                Qt.AlignmentFlag.AlignCenter,
                label_text,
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

        # Draw subtle dotted baseline across unrecorded gaps between spans.
        if len(display_spans) > 1:
            gap_pen = QPen(
                QColor(MOSS_2),
                2.0,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
            )
            gap_pen.setDashPattern([1.0, 3.0])
            p.setPen(gap_pen)
            for prev_span, next_span in zip(display_spans, display_spans[1:], strict=False):
                x0 = position(prev_span[-1][0], 0).x() + 6.0
                x1 = position(next_span[0][0], 0).x() - 6.0
                if x1 > x0 + 4.0:
                    y0 = area.bottom() - 0.5
                    p.drawLine(QPointF(x0, y0), QPointF(x1, y0))

        p.save()
        p.setClipRect(area.adjusted(-3, -3, 3, 3))
        gradient = QLinearGradient(area.topLeft(), area.bottomLeft())
        gradient.setColorAt(0, QColor(61, 90, 71, 38))
        gradient.setColorAt(1, QColor(61, 90, 71, 0))
        line_pen = QPen(
            QColor(MOSS),
            2.0,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        for span in display_spans:
            pts = [position(ts, w) for ts, w in span]
            if len(pts) > 1:
                path = self._line_path(pts)
                fill = QPainterPath(path)
                fill.lineTo(pts[-1].x(), area.bottom())
                fill.lineTo(pts[0].x(), area.bottom())
                fill.closeSubpath()
                p.fillPath(fill, gradient)
                p.setPen(line_pen)
                p.drawPath(path)
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(MOSS))
                p.drawEllipse(pts[0], 3.0, 3.0)
        p.restore()

        index = self.hover_index if self.hover_index is not None else len(self.points) - 1
        ts, raw_watts = self.points[index]
        is_latest = self.hover_index is None
        marker_watts = self._eval_display_watts(display_spans, ts, raw_watts)
        point = position(ts, marker_watts)
        isolated_latest = (
            is_latest
            and len(raw_groups[-1]) == 1
            and (len(raw_groups) == 1 or raw_groups[-1][0][0] - raw_groups[-2][-1][0] > 180)
        )

        if self.hover_index is not None or isolated_latest:
            cursor_pen = QPen(QColor(MOSS_2 if self.hover_index is not None else SAND), 1.0)
            cursor_pen.setDashPattern([2.0, 4.0])
            p.setPen(cursor_pen)
            top_y = area.top() if self.hover_index is not None else point.y()
            p.drawLine(QPointF(point.x(), top_y), QPointF(point.x(), area.bottom()))

        # Sand halo + dot.
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(201, 153, 90, 50))
        p.drawEllipse(point, 10.0, 10.0)
        p.setPen(QPen(QColor(CARD), 2.2))
        p.setBrush(QColor(SAND))
        p.drawEllipse(point, 4.5, 4.5)

        # Warm fog-stone floating tooltip pill harmonized with the hero banner.
        time_str = f"{datetime.fromtimestamp(ts):%H:%M}"
        watts_str = f"{raw_watts:.1f} W"
        time_font = font(11)
        watts_font = font(11, weight=QFont.Weight.DemiBold)
        p.setFont(time_font)
        tw = p.fontMetrics().horizontalAdvance(time_str)
        p.setFont(watts_font)
        ww = p.fontMetrics().horizontalAdvance(watts_str)
        gap = 8
        width = tw + gap + ww + 22
        height = 26
        bx = min(max(point.x() - width / 2, area.left()), area.right() - width)
        by = max(2.0, point.y() - 42)
        bubble = QRectF(bx, by, width, height)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(TIP_BG))
        p.drawRoundedRect(bubble, 10, 10)
        dim_text = QColor(241, 240, 236, 158)
        p.setFont(time_font)
        p.setPen(dim_text)
        p.drawText(
            QRectF(bx + 11, by, tw, height),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            time_str,
        )
        p.setFont(watts_font)
        p.setPen(QColor("#F2F1EC"))
        p.drawText(
            QRectF(bx + 11 + tw + gap, by, ww, height),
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
        self.setMinimumSize(200, 102)
        self.setMaximumHeight(126)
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
        bar_area_h = max(36.0, self.height() - top_pad - bottom_pad)
        area = QRectF(4, top_pad, self.width() - 8, bar_area_h)
        maximum = max(max(day.kwh for day in self.days), 0.01)
        slot = area.width() / count
        width = min(8.0, slot * 0.56) if compact else min(16.0, slot * 0.42)
        top_r = min(4.0, width / 2.0) if compact else min(8.0, width / 2.0)
        bot_r = min(2.0, width / 3.0) if compact else 3.0

        for i, day in enumerate(self.days):
            is_today = day.day == self.today
            x = area.left() + (i + 0.5) * slot

            p.setPen(Qt.PenStyle.NoPen)
            if day.recorded_seconds:
                fill_h = max(top_r + bot_r, day.kwh / maximum * area.height())
                rect = QRectF(x - width / 2, area.bottom() - fill_h, width, fill_h)
                path = QPainterPath()
                path.moveTo(rect.left(), rect.top() + top_r)
                path.quadTo(rect.left(), rect.top(), rect.left() + top_r, rect.top())
                path.lineTo(rect.right() - top_r, rect.top())
                path.quadTo(rect.right(), rect.top(), rect.right(), rect.top() + top_r)
                path.lineTo(rect.right(), rect.bottom() - bot_r)
                path.quadTo(rect.right(), rect.bottom(), rect.right() - bot_r, rect.bottom())
                path.lineTo(rect.left() + bot_r, rect.bottom())
                path.quadTo(rect.left(), rect.bottom(), rect.left(), rect.bottom() - bot_r)
                path.closeSubpath()
                p.setBrush(QColor(MOSS if is_today else MOSS_3))
                p.drawPath(path)
            else:
                empty_rect = QRectF(x - width / 2, area.bottom() - 2.0, width, 2.0)
                p.setBrush(QColor(LINE))
                p.drawRoundedRect(empty_rect, 1.0, 1.0)

            if not compact:
                p.setFont(
                    display_font(
                        13,
                        QFont.Weight.DemiBold if is_today else QFont.Weight.Light,
                    )
                )
                p.setPen(QColor(INK if is_today else TEXT_2))
                value = f"{day.kwh:.2f}" if day.recorded_seconds else "—"
                p.drawText(
                    QRectF(x - 28, area.top() - 22, 56, 18),
                    Qt.AlignmentFlag.AlignCenter,
                    value,
                )

            if not compact or i % 5 == 0 or i == count - 1:
                p.setFont(
                    font(11, weight=QFont.Weight.DemiBold if is_today else QFont.Weight.Normal)
                )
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

from datetime import date, datetime

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QImage

from powerlog.storage import day_bounds
from powerlog.widgets import CARD, PowerChart, PowerSundial, bucket_quarter_hours


def test_chart_path_preserves_power_and_time_bounds(qapp):
    chart = PowerChart()
    for values in (
        [(0, 0), (60, 100), (120, 100), (180, 0)],
        [(0, 0), (60, 0), (120, 100)],
        [(0, 100), (1, 0), (90, 100)],
    ):
        path = chart._line_path([QPointF(x, y) for x, y in values])
        previous_x = -1
        for index in range(301):
            point = path.pointAtPercent(index / 300)
            assert -1e-9 <= point.y() <= 100 + 1e-9
            assert point.x() >= previous_x - 1e-9
            previous_x = point.x()


def test_chart_smoothing_and_hour_ticks(qapp):
    day = date(2026, 12, 22)
    lower, _ = day_bounds(day)
    chart = PowerChart()
    chart.resize(1060, 240)

    # Noisy 1-minute samples across two spans + one isolated trailing point.
    points: list[tuple[float, float]] = []
    spans: list[tuple[float, float]] = []
    for minute in range(210, 420):
        ts = lower + minute * 60
        watts = 25.0 + (75.0 if minute % 2 == 0 else 5.0)
        if points and ts - points[-1][0] <= 90:
            spans.append((points[-1][0], ts))
        points.append((ts, watts))
    for minute in range(480, 620):
        ts = lower + minute * 60
        watts = 60.0 + (40.0 if minute % 3 == 0 else -15.0)
        if points and ts - points[-1][0] <= 90:
            spans.append((points[-1][0], ts))
        points.append((ts, watts))
    # Isolated trailing sample hours later.
    points.append((lower + 907 * 60, 33.87))

    chart.set_data(day, points, spans)
    t0, t1 = chart.time_bounds()
    ticks = chart._hour_ticks(t0, t1, chart.plot_rect().width())
    assert len(ticks) >= 4
    assert all(label.endswith(":00") for _, label in ticks)

    raw_first_span = points[:210]
    smoothed = chart._smooth_span(raw_first_span, bucket_seconds=360.0)
    assert smoothed[0][0] == raw_first_span[0][0]
    assert smoothed[-1][0] == raw_first_span[-1][0]
    assert len(smoothed) < len(raw_first_span)
    assert all(30.0 <= w <= 100.0 for _, w in smoothed)

    assert not chart.grab().toImage().isNull()


def test_chart_isolated_point_does_not_fill_following_span(qapp):
    day = date(2026, 12, 25)
    lower, _ = day_bounds(day)
    chart = PowerChart()
    chart.resize(800, 240)

    points: list[tuple[float, float]] = []
    spans: list[tuple[float, float]] = []

    def add_span(samples: list[tuple[int, float]]):
        prev_ts: float | None = None
        for minute, watts in samples:
            ts = lower + minute * 60
            if prev_ts is not None:
                spans.append((prev_ts, ts))
            points.append((ts, watts))
            prev_ts = ts

    add_span([(m, 50.0) for m in range(0, 121, 10)])
    # Isolated single-point span that sets the painter brush to MOSS.
    points.append((lower + 180 * 60, 30.0))
    # Subsequent multi-point arch: starts and ends at 30 W, peaks at 90 W.
    arch = (
        [(m, 30.0) for m in range(240, 301, 10)]
        + [(m, 90.0) for m in range(360, 481, 10)]
        + [(m, 30.0) for m in range(540, 601, 10)]
    )
    add_span(arch)

    chart.set_data(day, points, spans)
    image = QImage(chart.size(), QImage.Format.Format_ARGB32)
    image.fill(QColor(CARD))
    chart.render(image)

    area = chart.plot_rect()
    t0, t1 = chart.time_bounds()
    x_mid = round(area.left() + (lower + 420 * 60 - t0) / (t1 - t0) * area.width())
    top = 110.0
    y_interior = round(area.bottom() - 75.0 / top * area.height())
    y_curve = round(area.bottom() - 90.0 / top * area.height())

    interior = image.pixelColor(x_mid, y_interior)
    assert interior.red() > 190 and interior.green() > 190 and interior.blue() > 190

    stroke_band = [image.pixelColor(x_mid, y) for y in range(y_curve - 3, y_curve + 4)]
    assert any(c.red() < 120 and c.green() < 130 and c.blue() < 120 for c in stroke_band)


def test_sundial_buckets_and_renders(qapp):
    day = date(2026, 11, 26)
    lower, _ = day_bounds(day)
    points = [
        (lower + 8 * 3600 + 60, 100.0),
        (lower + 8 * 3600 + 120, 140.0),
        (lower + 14 * 3600 + 1800, 220.0),
    ]
    slots = bucket_quarter_hours(day, points)
    assert len(slots) == 96
    assert slots[32] == 120.0
    assert slots[58] == 220.0
    assert slots[0] == 0.0

    for kwargs, size in (({}, (360, 360)), ({"dark": True, "compact": True}, (196, 196))):
        dial = PowerSundial(**kwargs)
        dial.resize(*size)
        dial.set_data(day, points, datetime(2026, 11, 26, 14, 40).astimezone())
        assert dial.now_hour is not None
        assert 14.5 < dial.now_hour < 14.8
        assert not dial.grab().toImage().isNull()

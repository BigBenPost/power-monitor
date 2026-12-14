from datetime import date, datetime

from PySide6.QtCore import QPointF

from powerlog.storage import day_bounds
from powerlog.widgets import PowerChart, PowerSundial, bucket_quarter_hours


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

    dial = PowerSundial()
    dial.resize(360, 360)
    dial.set_data(day, points, datetime(2026, 11, 26, 14, 40).astimezone())
    assert dial.now_hour is not None
    assert 14.5 < dial.now_hour < 14.8
    assert not dial.grab().toImage().isNull()

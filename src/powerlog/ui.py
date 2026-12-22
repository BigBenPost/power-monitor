from __future__ import annotations

import csv
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from PySide6.QtCore import QDate, QPointF, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QDateEdit,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QSystemTrayIcon,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from powerlog import __version__
from powerlog.brand import CONTACT_EMAIL
from powerlog.controller import Controller
from powerlog.storage import Settings, day_bounds
from powerlog.widgets import (
    HERO_MUTED_DOT,
    HERO_SAND,
    MOSS,
    SAND,
    TEXT_2,
    TEXT_3,
    DailyBars,
    HaloDot,
    PowerChart,
    PowerSundial,
    display_font,
    icon,
)

STYLE = """
QWidget {
  color: #222823;
  font-family: "Segoe UI Variable Text", "Segoe UI", "DengXian", "Microsoft YaHei UI", sans-serif;
  font-size: 13px;
}
QMainWindow, QWidget#surface { background: #EAE9E3; }
QWidget#topbar { background: #EAE9E3; border: none; }
QLabel { background: transparent; border: none; }
QLabel#brand-sub { color: #989F99; font-size: 13px; }
QLabel#muted { color: #5F6962; font-size: 12px; }
QLabel#tertiary { color: #989F99; font-size: 11px; }
QLabel#section {
  font-family: "DengXian", "Microsoft YaHei UI", sans-serif;
  color: #222823; font-size: 16px; font-weight: 700;
}
QLabel#card-sub { color: #5F6962; font-size: 12px; }
QLabel#hero-title {
  font-family: "DengXian", "Microsoft YaHei UI", sans-serif;
  color: #F0EEE9; font-size: 16px; font-weight: 700;
}
QLabel#hero-sub { color: rgba(240, 238, 233, 163); font-size: 12px; }
QLabel#hero-meta { color: rgba(240, 238, 233, 163); font-size: 12px; }
QLabel#hero-k { color: rgba(240, 238, 233, 163); font-size: 12px; }
QLabel#hero-d { color: rgba(240, 238, 233, 163); font-size: 12px; }
QLabel#hero-power {
  font-family: "Segoe UI Variable Display", "Segoe UI Light", "Segoe UI", sans-serif;
  font-size: 38px; font-weight: 300; color: #E7CEA4;
}
QLabel#hero-metric {
  font-family: "Segoe UI Variable Display", "Segoe UI Light", "Segoe UI", sans-serif;
  font-size: 34px; font-weight: 300; color: #F0EEE9;
}
QLabel#field-label { color: #989F99; font-size: 11px; }
QLabel#sensor-watts {
  font-family: "Segoe UI Variable Display", "Segoe UI", "Microsoft YaHei UI", sans-serif;
  font-size: 15px; font-weight: 400; color: #222823;
}
QLabel#brand-title {
  font-family: "Segoe UI Variable Display", "Segoe UI", "Microsoft YaHei UI", sans-serif;
  font-size: 17px; font-weight: 600; color: #222823;
}

QFrame#card {
  background: #F6F5F1; border: 1px solid #E0DED6; border-radius: 22px;
}
QFrame#hero-banner {
  background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #5A5854, stop:1 #514F4B);
  border: 1px solid #514F4B; border-radius: 22px;
}
QFrame#hero-power-box {
  background: rgba(240, 238, 233, 20);
  border: 1px solid rgba(240, 238, 233, 38);
  border-radius: 18px;
}
QFrame#hero-vdivider {
  background: rgba(240, 238, 233, 36); border: none; max-width: 1px; min-width: 1px;
}
QFrame#notice {
  background: #F1E5D2; border: 1px solid #E3D1B3; border-radius: 14px;
}
QFrame#divider { background: #E5E3DC; border: none; max-height: 1px; min-height: 1px; }
QFrame#nav-pill {
  background: rgba(255, 255, 255, 118);
  border: 1px solid rgba(34, 40, 35, 10);
  border-radius: 19px;
}
QFrame#segment-group {
  background: #EDECE6; border: none; border-radius: 13px;
}
QFrame#field-box {
  background: #F6F5F1; border: 1px solid #E5E3DC; border-radius: 16px;
}

QPushButton {
  background: #F6F5F1; border: 1px solid #E0DED6; border-radius: 18px;
  padding: 8px 20px; min-height: 18px; color: #222823; font-weight: 500;
}
QPushButton:hover { background: #EDECE6; border-color: #CDD5C9; }
QPushButton:pressed { background: #E5E3DC; }
QPushButton:focus, QDateEdit:focus, QDoubleSpinBox:focus { border: 1.5px solid #3D5A47; }
QPushButton:disabled { color: #989F99; }
QPushButton#primary {
  background: #3D5A47; color: #F1F4EE; border-color: #3D5A47;
}
QPushButton#primary:hover { background: #33503D; border-color: #33503D; }
QPushButton#link {
  color: #3D5A47; background: transparent; border: none; padding: 3px;
  font-size: 12px; font-weight: 600;
}
QPushButton#link:hover { color: #283E30; }
QPushButton#nav {
  text-align: center; background: transparent; border: none;
  border-radius: 15px; padding: 6px 22px; min-height: 18px;
  font-size: 13px; font-weight: 400; color: #5F6962;
}
QPushButton#nav:hover { color: #222823; background: transparent; }
QPushButton#nav:checked {
  background: #F6F5F1; color: #222823; font-weight: 600;
}
QPushButton#segment {
  background: transparent; border: none; border-radius: 10px;
  padding: 3px 12px; min-height: 14px; font-size: 11px;
  font-weight: 400; color: #5F6962;
}
QPushButton#segment:hover { color: #222823; background: transparent; }
QPushButton#segment:checked {
  background: #F6F5F1; color: #222823; font-weight: 600;
}

QProgressBar {
  background: #ECEBE5; border: none; border-radius: 2px;
  max-height: 5px; min-height: 5px;
}
QProgressBar::chunk { background: #3D5A47; border-radius: 2px; }
QProgressBar#bar-sage::chunk { background: #8DA491; border-radius: 2px; }
QProgressBar#bar-moss::chunk { background: #3D5A47; border-radius: 2px; }

QTableWidget {
  background: #F6F5F1; alternate-background-color: #F0EFEA;
  border: none; gridline-color: #E8E6DF;
  selection-background-color: #3D5A47; selection-color: #F1F4EE;
  outline: none;
}
QTableWidget::item { padding: 8px 12px; border: none; }
QHeaderView::section {
  background: #F6F5F1; color: #989F99; font-size: 11px; font-weight: 400;
  border: none; border-bottom: 1px solid #E5E3DC; padding: 8px 12px; text-align: left;
}

QDoubleSpinBox, QDateEdit {
  background: #F6F5F1; border: 1px solid #E5E3DC; border-radius: 14px;
  padding: 7px 14px; min-height: 20px; color: #222823;
}
QDateEdit::drop-down {
  subcontrol-origin: padding; subcontrol-position: center right;
  width: 24px; border: none; background: transparent;
}
QDoubleSpinBox#field-spin {
  font-family: "Segoe UI Variable Display", "Segoe UI Light",
               "Segoe UI", "Microsoft YaHei UI", sans-serif;
  font-size: 22px; font-weight: 300;
  background: transparent; border: none; border-radius: 0;
  padding: 2px 0; min-height: 28px; color: #222823;
}
QDoubleSpinBox#field-spin:focus { border: none; }

QCheckBox { spacing: 9px; padding: 6px 0; color: #222823; }
QCheckBox::indicator { width: 16px; height: 16px; }

QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: #EAE9E3; }
QScrollBar:vertical { background: transparent; width: 6px; margin: 4px 0; }
QScrollBar::handle:vertical { background: #C8C6BE; border-radius: 3px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QToolTip {
  color: #F2F1EC; background: #514F4B; border: none;
  border-radius: 8px; padding: 6px 10px;
}
QMenu {
  background: #F6F5F1; border: 1px solid #E0DED6;
  padding: 5px; border-radius: 12px;
}
QMenu::item { padding: 7px 22px; border-radius: 8px; }
QMenu::item:selected { background: #EAE9E3; }
"""

HERO_UNIT_COLOR = "rgba(240, 238, 233, 163)"


def format_watts_rich(watts: float, unit_color: str, unit_px: int) -> str:
    return (
        f"{watts:.1f}"
        f'<span style="font-size:{unit_px}px;font-weight:400;color:{unit_color};"> W</span>'
    )


def format_cost_rich(cost: float, unit_color: str, unit_px: int) -> str:
    return (
        f'<span style="font-size:{unit_px}px;font-weight:400;color:{unit_color};">¥</span>'
        f" {cost:.2f}"
    )


def label(text="", role="", wrap=False):
    widget = QLabel(text)
    widget.setObjectName(role)
    widget.setWordWrap(wrap)
    return widget


def button(text, callback, role=""):
    widget = QPushButton(text)
    widget.setObjectName(role)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.clicked.connect(callback)
    return widget


def card(margins=(24, 20, 24, 20), spacing=12):
    widget = QFrame()
    widget.setObjectName("card")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return widget, layout


def segment_group(items: list[tuple[str, object]], checked_index: int = 0):
    frame = QFrame()
    frame.setObjectName("segment-group")
    layout = QHBoxLayout(frame)
    layout.setContentsMargins(3, 3, 3, 3)
    layout.setSpacing(2)
    buttons = []
    for i, (text, callback) in enumerate(items):
        btn = button(text, callback, "segment")
        btn.setCheckable(True)
        btn.setChecked(i == checked_index)
        layout.addWidget(btn)
        buttons.append(btn)
    return frame, buttons


def table(headers):
    widget = QTableWidget(0, len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.verticalHeader().hide()
    widget.verticalHeader().setDefaultSectionSize(42)
    widget.setShowGrid(False)
    widget.setAlternatingRowColors(True)
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    widget.horizontalHeader().setDefaultAlignment(
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    )
    widget.setMinimumWidth(0)
    widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    return widget


def duration(seconds):
    minutes = int(seconds // 60)
    return f"{minutes // 60} 小时 {minutes % 60:02} 分钟"


class SundialDateEdit(QDateEdit):
    """QDateEdit with a clean vector chevron inside the rounded pill."""

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(
            QPen(
                QColor(TEXT_2),
                1.5,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
        )
        cx = self.width() - 16.0
        cy = self.height() / 2.0
        p.drawLine(QPointF(cx - 4.0, cy - 2.0), QPointF(cx, cy + 2.5))
        p.drawLine(QPointF(cx, cy + 2.5), QPointF(cx + 4.0, cy - 2.0))


class SettingsPage(QWidget):
    def __init__(self, controller: Controller, on_save):
        super().__init__()
        self.ctrl, self.on_save = controller, on_save
        self.dirty = False
        self.ids = []
        self.missing = set()
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 0)
        root.setSpacing(16)

        sensor_card, layout = card()
        heading = QHBoxLayout()
        heading.addWidget(label("功率传感器", "section"))
        heading.addStretch()
        heading.addWidget(button("刷新传感器", self.ctrl.poll, "link"))
        layout.addLayout(heading)
        layout.addWidget(
            label(
                "选择互不重叠的功率项目，例如 CPU Package + GPU Power。"
                "选择总功率后，请勿再叠加其子项。",
                "muted",
                True,
            )
        )
        self.sensors_table = table(["计入", "传感器 / ID", "当前功率"])
        self.sensors_table.setAccessibleName("选择计入耗电统计的 AIDA64 功率传感器")
        self.sensors_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.sensors_table.setColumnWidth(0, 64)
        self.sensors_table.setMinimumHeight(190)
        self.sensors_table.itemChanged.connect(self.mark_dirty)
        layout.addWidget(self.sensors_table)
        layout.addWidget(
            label(
                "没有出现传感器？在 AIDA64 → 文件 → 设置 → 硬件监控 → 外部程序中，"
                "启用共享内存，并勾选需要导出的功率项目。",
                "tertiary",
                True,
            )
        )
        root.addWidget(sensor_card, 3)

        options, layout = card()
        layout.addWidget(label("估算与后台运行", "section"))
        fields_row = QHBoxLayout()
        fields_row.setSpacing(16)

        tariff_box = QFrame()
        tariff_box.setObjectName("field-box")
        tl = QVBoxLayout(tariff_box)
        tl.setContentsMargins(16, 10, 16, 10)
        tl.setSpacing(2)
        tl.addWidget(label("电价 · 元/kWh", "field-label"))
        self.tariff = QDoubleSpinBox()
        self.tariff.setObjectName("field-spin")
        self.tariff.setFont(display_font(20, QFont.Weight.Light))
        self.tariff.setAccessibleName("每千瓦时电价，单位元")
        self.tariff.setRange(0, 100)
        self.tariff.setDecimals(4)
        self.tariff.setSingleStep(0.01)
        self.tariff.setSuffix(" 元 / kWh")
        self.tariff.valueChanged.connect(self.mark_dirty)
        tl.addWidget(self.tariff)
        fields_row.addWidget(tariff_box, 1)

        overhead_box = QFrame()
        overhead_box.setObjectName("field-box")
        ol = QVBoxLayout(overhead_box)
        ol.setContentsMargins(16, 10, 16, 10)
        ol.setSpacing(2)
        ol.addWidget(label("额外功率 · W", "field-label"))
        self.overhead = QDoubleSpinBox()
        self.overhead.setObjectName("field-spin")
        self.overhead.setFont(display_font(20, QFont.Weight.Light))
        self.overhead.setAccessibleName("额外固定功率，单位瓦")
        self.overhead.setRange(0, 10000)
        self.overhead.setDecimals(1)
        self.overhead.setSuffix(" W")
        self.overhead.valueChanged.connect(self.mark_dirty)
        ol.addWidget(self.overhead)
        fields_row.addWidget(overhead_box, 1)

        layout.addLayout(fields_row)
        layout.addWidget(
            label(
                "额外功率用于粗略补偿未被传感器覆盖的设备，默认为 0。"
                "修改电价会按新单价显示所有历史电费，不影响耗电量。",
                "muted",
                True,
            )
        )
        self.tray_check = QCheckBox("关闭窗口时收起到托盘，继续每分钟记录")
        self.tray_check.stateChanged.connect(self.mark_dirty)
        layout.addWidget(self.tray_check)
        root.addWidget(options)

        data_row = QHBoxLayout()
        path_label = label(f"数据保存在本机：{self.ctrl.store.path}", "muted", True)
        path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        path_label.setMinimumWidth(0)
        path_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        data_row.addWidget(path_label, 1)
        data_row.addWidget(button("打开文件夹 →", self.open_folder, "link"))
        root.addLayout(data_row)

        self.author_label = label(
            f"Powerlog v{__version__} · Have a problem? Contact "
            f'<a href="mailto:{CONTACT_EMAIL}" style="color:#3D5A47;">{CONTACT_EMAIL}</a>',
            "muted",
            True,
        )
        self.author_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.author_label.setOpenExternalLinks(True)
        root.addWidget(self.author_label)

        bottom = QHBoxLayout()
        bottom.setSpacing(12)
        self.feedback = label("修改传感器或额外功率后，将从新的有效采样重新累计。", "muted", True)
        bottom.addWidget(self.feedback, 1)
        bottom.addWidget(button("还原修改", self.reload))
        self.save_button = button("保存设置", self.save, "primary")
        bottom.addWidget(self.save_button)
        root.addLayout(bottom)
        self.reload()

    def mark_dirty(self, *args):
        self.dirty = True
        self.feedback.setText("有未保存的修改")

    def checked_ids(self):
        return tuple(
            sensor_id
            for i, sensor_id in enumerate(self.ids)
            if self.sensors_table.item(i, 0).checkState() == Qt.CheckState.Checked
        )

    def reload(self):
        settings = self.ctrl.store.load_settings()
        self.tariff.setValue(settings.tariff)
        self.overhead.setValue(settings.overhead_watts)
        self.tray_check.setChecked(settings.close_to_tray)
        self.dirty = False
        self.refresh_sensors(force=True)
        self.feedback.setText("修改传感器或额外功率后，将从新的有效采样重新累计。")

    def refresh_sensors(self, force=False):
        sensor_key = (tuple(self.ctrl.sensors), self.ctrl.connected)
        if not force and sensor_key == getattr(self, "_sensor_key", None):
            return
        checked = (
            self.checked_ids()
            if self.dirty and not force
            else self.ctrl.store.load_settings().sensor_ids
        )
        sensors = {sensor.id: sensor for sensor in self.ctrl.sensors}
        ids = list(sensors) + sorted(set(checked) - sensors.keys())
        self.sensors_table.blockSignals(True)
        self.sensors_table.setRowCount(len(ids))
        self.ids = ids
        self.missing = set(checked) - sensors.keys()
        for i, sensor_id in enumerate(ids):
            check = QTableWidgetItem()
            check.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            check.setCheckState(
                Qt.CheckState.Checked if sensor_id in checked else Qt.CheckState.Unchecked
            )
            self.sensors_table.setItem(i, 0, check)
            sensor = sensors.get(sensor_id)
            text = f"{sensor.label}  ·  {sensor_id}" if sensor else sensor_id
            self.sensors_table.setItem(i, 1, QTableWidgetItem(text))
            value = f"{sensor.watts:.1f} W" if sensor and self.ctrl.connected else "暂不可用"
            self.sensors_table.setItem(i, 2, QTableWidgetItem(value))
        self.sensors_table.blockSignals(False)
        self._sensor_key = sensor_key

    def save(self):
        try:
            old = self.ctrl.store.load_settings()
            new = Settings(
                self.checked_ids(),
                self.tariff.value(),
                self.overhead.value(),
                self.tray_check.isChecked(),
            )
            self.ctrl.store.save_settings(new)
            self.dirty = False
            if old.signature != new.signature:
                self.ctrl.reset_sampling()
            self.feedback.setText("已保存")
            self.on_save()
            self.ctrl.poll()
        except (ValueError, sqlite3.Error) as exc:
            QMessageBox.warning(self, "无法保存设置", str(exc))

    def open_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.ctrl.store.path.parent)))


class MainWindow(QMainWindow):
    def __init__(self, controller: Controller, demo=False):
        super().__init__()
        self.ctrl, self.demo = controller, demo
        self.history_day = controller.clock().date()
        self.period = 7
        self.chart_offset = 0
        self.quitting = False
        self.tray_notified = False
        self._overview_key = self._history_key = self._history_table_key = None
        self._sensor_rows_key = None
        self.export_dialog = None
        self.setWindowTitle("电量 · Powerlog" + (" · 演示模式" if demo else ""))
        self.setWindowIcon(icon("power", MOSS, 32))
        self.resize(1180, 820)
        self.setMinimumSize(880, 700)
        self.setStyleSheet(STYLE)

        surface = QWidget()
        surface.setObjectName("surface")
        self.setCentralWidget(surface)
        outer = QVBoxLayout(surface)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        topbar = QWidget()
        topbar.setObjectName("topbar")
        topbar_layout = QHBoxLayout(topbar)
        topbar_layout.setContentsMargins(32, 20, 32, 6)
        topbar_layout.setSpacing(0)

        brand_box = QHBoxLayout()
        brand_box.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(icon("power", MOSS, 28).pixmap(28, 28))
        brand_box.addWidget(logo)
        brand_name = label("Powerlog", "brand-title")
        brand_box.addWidget(brand_name)
        brand_box.addWidget(label("电量", "brand-sub"))
        topbar_layout.addLayout(brand_box)

        topbar_layout.addStretch()

        nav_pill = QFrame()
        nav_pill.setObjectName("nav-pill")
        nav_layout = QHBoxLayout(nav_pill)
        nav_layout.setContentsMargins(4, 4, 4, 4)
        nav_layout.setSpacing(2)
        self.nav_buttons = []
        for index, text in enumerate(("概览", "历史", "设置")):
            item = button(text, lambda checked=False, i=index: self.show_page(i), "nav")
            item.setCheckable(True)
            nav_layout.addWidget(item)
            self.nav_buttons.append(item)
        topbar_layout.addWidget(nav_pill)

        topbar_layout.addStretch()

        status_box = QHBoxLayout()
        status_box.setSpacing(6)
        self.status_dot = HaloDot(MOSS, core_radius=3.5, halo_alpha=34)
        status_box.addWidget(self.status_dot)
        self.status_label = label("正在连接…", "muted")
        status_box.addWidget(self.status_label)
        topbar_layout.addLayout(status_box)

        outer.addWidget(topbar)

        main = QWidget()
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(32, 12, 32, 16)
        main_layout.setSpacing(12)

        self.notice = QFrame()
        self.notice.setObjectName("notice")
        notice_row = QHBoxLayout(self.notice)
        notice_row.setContentsMargins(16, 8, 16, 8)
        self.notice_label = label("", wrap=True)
        notice_row.addWidget(self.notice_label, 1)
        notice_row.addWidget(button("查看设置 →", lambda: self.show_page(2), "link"))
        main_layout.addWidget(self.notice)

        self.pages = QStackedWidget()
        self.overview = self.build_overview()
        self.history = self.build_history()
        self.settings_page = SettingsPage(self.ctrl, self.refresh)
        for page in (self.overview, self.history, self.settings_page):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(page)
            self.pages.addWidget(scroll)
        main_layout.addWidget(self.pages, 1)

        footer = QHBoxLayout()
        footer.setContentsMargins(4, 0, 4, 0)
        footer.addWidget(label("所选硬件功耗估算 · 数据缺口不累计", "tertiary"))
        footer.addStretch()
        self.footer_updated_label = label("", "tertiary")
        self.updated_label = self.footer_updated_label
        footer.addWidget(self.footer_updated_label)
        main_layout.addLayout(footer)

        outer.addWidget(main, 1)
        self.setup_tray()
        self.ctrl.updated.connect(self.refresh)
        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(15000)
        self.clock_timer.timeout.connect(self.refresh)
        self.clock_timer.start()
        self.show_page(0)

    def build_overview(self):
        page = QWidget()
        root = QVBoxLayout(page)
        root.setContentsMargins(0, 2, 0, 0)
        root.setSpacing(16)

        # Row 1: Fog-stone hero banner (sundial + date summary + live power box + cost + peak).
        hero = QFrame()
        hero.setObjectName("hero-banner")
        hero.setFixedHeight(210)
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(20, 12, 20, 12)
        hl.setSpacing(12)

        self.sundial = PowerSundial(dark=True, compact=True)
        self.energy_label = self.sundial.energy_label
        hl.addWidget(self.sundial, 0, Qt.AlignmentFlag.AlignVCenter)

        meta_col = QVBoxLayout()
        meta_col.setContentsMargins(8, 0, 8, 0)
        meta_col.setSpacing(6)
        meta_col.addStretch()
        date_row = QHBoxLayout()
        date_row.setSpacing(8)
        date_row.addWidget(label("今日", "hero-title"))
        self.date_label = label("", "hero-sub")
        self.date_label.setMinimumWidth(0)
        self.date_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        date_row.addWidget(self.date_label, 1)
        meta_col.addLayout(date_row)
        meta_col.addSpacing(4)
        self.recorded_label = label("尚未开始记录", "hero-meta")
        self.recorded_label.setMinimumWidth(0)
        self.recorded_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        meta_col.addWidget(self.recorded_label)
        self.avg_power_label = label("平均功率 —", "hero-meta")
        self.avg_power_label.setMinimumWidth(0)
        self.avg_power_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        meta_col.addWidget(self.avg_power_label)
        dial_note = label("一圈即一天 · 每格 15 分钟", "hero-meta")
        dial_note.setMinimumWidth(0)
        dial_note.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        meta_col.addWidget(dial_note)
        meta_col.addStretch()
        hl.addLayout(meta_col, 3)

        power_font = display_font(38, QFont.Weight.Light, -0.8)
        stat_font = display_font(34, QFont.Weight.Light, -0.8)

        power_box = QFrame()
        power_box.setObjectName("hero-power-box")
        power_box.setFixedHeight(150)
        power_box.setMinimumWidth(182)
        power_box.setMaximumWidth(248)
        pl = QVBoxLayout(power_box)
        pl.setContentsMargins(20, 18, 20, 18)
        pl.setSpacing(8)
        pk_row = QHBoxLayout()
        pk_row.setSpacing(6)
        self.live_dot = HaloDot(HERO_SAND, core_radius=3.5, halo_alpha=52)
        pk_row.addWidget(self.live_dot)
        pk_row.addWidget(label("当前功率", "hero-k"))
        pk_row.addStretch()
        pl.addLayout(pk_row)
        pl.addStretch()
        self.power_label = label("— W", "hero-power")
        self.power_label.setFont(power_font)
        self.power_label.setMinimumWidth(0)
        self.power_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        pl.addWidget(self.power_label)
        pl.addStretch()
        pl.addWidget(label("每 60 秒采样", "hero-d"))
        hl.addWidget(power_box, 3, Qt.AlignmentFlag.AlignVCenter)

        cost_col = QVBoxLayout()
        cost_col.setContentsMargins(16, 0, 12, 0)
        cost_col.setSpacing(10)
        cost_col.addStretch()
        cost_col.addWidget(label("今日电费", "hero-k"))
        self.cost_label = label("¥ —", "hero-metric")
        self.cost_label.setFont(stat_font)
        self.cost_label.setMinimumWidth(0)
        self.cost_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        cost_col.addWidget(self.cost_label)
        self.tariff_note_label = label("0.60 元 / kWh", "hero-d")
        self.tariff_note_label.setMinimumWidth(0)
        self.tariff_note_label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        cost_col.addWidget(self.tariff_note_label)
        cost_col.addStretch()
        hl.addLayout(cost_col, 2)

        vdivider = QFrame()
        vdivider.setObjectName("hero-vdivider")
        vdivider.setFixedHeight(112)
        hl.addWidget(vdivider, 0, Qt.AlignmentFlag.AlignVCenter)

        peak_col = QVBoxLayout()
        peak_col.setContentsMargins(16, 0, 8, 0)
        peak_col.setSpacing(10)
        peak_col.addStretch()
        peak_col.addWidget(label("今日峰值", "hero-k"))
        self.peak_label = label("— W", "hero-metric")
        self.peak_label.setFont(stat_font)
        self.peak_label.setMinimumWidth(0)
        self.peak_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        peak_col.addWidget(self.peak_label)
        self.peak_time_label = label("暂无记录", "hero-d")
        self.peak_time_label.setMinimumWidth(0)
        self.peak_time_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        peak_col.addWidget(self.peak_time_label)
        peak_col.addStretch()
        hl.addLayout(peak_col, 2)

        root.addWidget(hero)

        # Row 2: Full-width smoothed power curve card.
        chart_card, chart_layout = card(margins=(24, 18, 24, 16), spacing=8)
        chart_header = QHBoxLayout()
        chart_header.setSpacing(10)
        chart_header.addWidget(label("功率变化", "section"))
        chart_header.addWidget(label("所选传感器合计 · W", "card-sub"))
        chart_header.addStretch()
        day_seg, self.chart_day_buttons = segment_group(
            [
                ("今日", lambda: self.set_chart_offset(0)),
                ("昨日", lambda: self.set_chart_offset(1)),
            ],
            checked_index=0,
        )
        chart_header.addWidget(day_seg)
        chart_layout.addLayout(chart_header)
        self.chart = PowerChart()
        chart_layout.addWidget(self.chart, 1)
        root.addWidget(chart_card, 3)

        # Row 3: Daily energy bars + Sensors side by side.
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(16)

        weekly, wl = card(margins=(24, 16, 24, 14), spacing=4)
        heading = QHBoxLayout()
        heading.setSpacing(10)
        heading.addWidget(label("每日耗电", "section"))
        heading.addWidget(label("kWh", "card-sub"))
        heading.addStretch()
        period_seg, self.period_buttons = segment_group(
            [
                ("7 天", lambda: self.set_period(7)),
                ("30 天", lambda: self.set_period(30)),
            ],
            checked_index=0 if self.period == 7 else 1,
        )
        heading.addWidget(period_seg)
        wl.addLayout(heading)
        self.bars = DailyBars()
        self.bars.day_clicked.connect(self.open_history)
        wl.addWidget(self.bars)
        bottom_row.addWidget(weekly, 7)

        sensors_card, sl = card(margins=(24, 16, 24, 14), spacing=10)
        sensors_card.setMinimumWidth(260)
        sensors_card.setMaximumWidth(380)
        s_heading = QHBoxLayout()
        s_heading.addWidget(label("传感器", "section"))
        s_heading.addStretch()
        s_heading.addWidget(button("配置 →", lambda: self.show_page(2), "link"))
        sl.addLayout(s_heading)
        self.sensor_rows = QVBoxLayout()
        self.sensor_rows.setSpacing(14)
        sl.addLayout(self.sensor_rows)
        sl.addStretch()
        bottom_row.addWidget(sensors_card, 4)

        root.addLayout(bottom_row)
        return page

    def build_history(self):
        page = QWidget()
        root = QVBoxLayout(page)
        root.setContentsMargins(0, 4, 0, 0)
        root.setSpacing(16)

        controls = QHBoxLayout()
        controls.setSpacing(12)
        self.history_date = SundialDateEdit()
        self.history_date.setCalendarPopup(True)
        self.history_date.setDisplayFormat("yyyy年MM月dd日")
        self.history_date.setDate(QDate(self.history_day))
        self.history_date.setMaximumDate(QDate(self.history_day))
        self.history_date.setAccessibleName("查看历史用电日期")
        self.history_date.dateChanged.connect(self.change_history_date)
        controls.addWidget(self.history_date)
        self.history_summary = label("", "muted")
        self.history_summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        controls.addWidget(self.history_summary, 1)
        controls.addWidget(button("导出近 30 天 CSV", self.export_csv))
        root.addLayout(controls)

        panel, layout = card()
        layout.addWidget(label("当日功率", "section"))
        self.history_chart = PowerChart()
        self.history_chart.setMinimumHeight(180)
        layout.addWidget(self.history_chart)
        root.addWidget(panel, 2)

        panel, layout = card()
        layout.addWidget(label("近 30 天记录", "section"))
        self.history_table = table(["日期", "耗电 kWh", "电费 元", "已记录", "峰值 W"])
        self.history_table.setMinimumHeight(220)
        self.history_table.itemSelectionChanged.connect(self.select_history_row)
        layout.addWidget(self.history_table)
        layout.addWidget(
            label("— 表示尚无有效累计区间；有数据的日期也可能包含未记录时段。", "tertiary")
        )
        root.addWidget(panel, 3)
        return page

    def setup_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        menu = QMenu(self)
        menu.addAction("显示 Powerlog", self.reveal)
        menu.addAction("立即采样", self.ctrl.poll)
        menu.addSeparator()
        menu.addAction("退出并停止记录", self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: (
                self.reveal()
                if reason
                in (
                    QSystemTrayIcon.ActivationReason.Trigger,
                    QSystemTrayIcon.ActivationReason.DoubleClick,
                )
                else None
            )
        )
        self.tray.setToolTip("电量 · Powerlog")
        self.tray.show()

    def reveal(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit_app(self):
        if self.settings_page.dirty:
            self.reveal()
            answer = QMessageBox.question(
                self,
                "有未保存的设置",
                "放弃未保存的修改并退出？",
                QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if answer != QMessageBox.StandardButton.Discard:
                return
        self.quitting = True
        QApplication.quit()

    def closeEvent(self, event):
        if self.quitting:
            event.accept()
            return
        if self.tray and self.ctrl.store.load_settings().close_to_tray and not self.quitting:
            self.hide()
            event.ignore()
            if not self.tray_notified:
                self.tray.showMessage("Powerlog 正在后台记录", "从托盘菜单退出可停止采样。")
                self.tray_notified = True
        else:
            event.ignore()
            self.quit_app()

    def show_page(self, index):
        self.pages.setCurrentIndex(index)
        for i, item in enumerate(self.nav_buttons):
            item.setChecked(i == index)
        self.refresh()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def set_period(self, days):
        self.period = days
        for item, value in zip(self.period_buttons, (7, 30), strict=True):
            item.setChecked(value == days)
        self.refresh()

    def set_chart_offset(self, offset):
        self.chart_offset = offset
        for item, value in zip(self.chart_day_buttons, (0, 1), strict=True):
            item.setChecked(value == offset)
        self.refresh()

    def open_history(self, day):
        self.history_date.setMaximumDate(QDate(self.ctrl.clock().date()))
        self.history_date.setDate(QDate(day))
        self.change_history_date(self.history_date.date())
        self.show_page(1)

    def change_history_date(self, value):
        self.history_day = value.toPython()
        self.refresh()

    def select_history_row(self):
        row = self.history_table.currentRow()
        if row >= 0:
            item = self.history_table.item(row, 0)
            if item:
                self.history_date.setDate(QDate.fromString(item.text(), "yyyy-MM-dd"))

    def refresh_history_chart(self):
        key = (self.history_day, day_bounds(self.history_day), self.ctrl.store.revision)
        if key == self._history_key:
            return
        total = self.ctrl.store.daily(self.history_day)
        self.history_chart.set_data(
            self.history_day,
            self.ctrl.store.points(self.history_day),
            self.ctrl.store.intervals(self.history_day),
        )
        if total.recorded_seconds:
            self.history_summary.setText(
                f"{total.kwh:.3f} kWh · 已记录 {duration(total.recorded_seconds)}"
            )
        else:
            self.history_summary.setText("暂无有效累计区间")
        self._history_key = key

    def refresh(self):
        try:
            self._refresh()
        except (sqlite3.Error, ValueError) as exc:
            self.notice.setVisible(True)
            self.notice_label.setText(f"无法读取本机记录：{exc}")
            self.status_dot.set_color(SAND)
            self.status_label.setText("数据读取失败")

    def _refresh(self):
        now = self.ctrl.clock()
        today = now.date()
        settings = self.ctrl.store.load_settings()
        total = self.ctrl.store.daily(today)
        self.date_label.setText(f"{now.month}月{now.day}日 · 星期{'一二三四五六日'[now.weekday()]}")
        fresh = self.ctrl.is_fresh(now)
        self.notice.setVisible(bool(self.ctrl.error) or not fresh)
        self.notice_label.setText(self.ctrl.error or "等待新的有效采样；空档时间不会计入耗电量。")

        if self.ctrl.connected and fresh:
            status, dot_color = "记录中", MOSS
        elif self.ctrl.connected and not settings.sensor_ids:
            status, dot_color = "已连接 · 待配置", SAND
        elif self.ctrl.connected:
            status, dot_color = "采样暂停", SAND
        else:
            status, dot_color = "未连接", TEXT_3
        if self.demo:
            status = "记录中 · 演示模式"
            dot_color = MOSS if fresh else SAND

        self.status_dot.set_color(dot_color)
        self.status_label.setText(status)
        self.status_label.setToolTip(self.ctrl.error)

        updated_text = (
            "更新于 " + now.fromtimestamp(self.ctrl.reading.timestamp).strftime("%H:%M")
            if self.ctrl.reading
            else "尚无有效采样"
        )
        self.footer_updated_label.setText(f"{updated_text} · v{__version__}")

        if self.tray:
            self.tray.setToolTip(f"Powerlog · 今日 {total.kwh:.3f} kWh\n{status}")
        if not self.isVisible():
            return
        page = self.pages.currentIndex()
        if page == 0:
            self.refresh_overview(now, today, total, settings, fresh)
        elif page == 1:
            self.history_date.setMaximumDate(QDate(today))
            self.refresh_history_chart()
            self.refresh_history_table(today, settings)
        else:
            self.settings_page.refresh_sensors()

    def refresh_overview(self, now, today, total, settings, fresh):
        if fresh:
            self.power_label.setText(
                format_watts_rich(self.ctrl.reading.watts, HERO_UNIT_COLOR, 16)
            )
        else:
            self.power_label.setText("— W")
        self.live_dot.set_color(HERO_SAND if fresh else HERO_MUTED_DOT)
        self.tariff_note_label.setText(f"{settings.tariff:.2f} 元 / kWh")

        key = (
            today,
            day_bounds(today),
            self.ctrl.store.revision,
            self.period,
            self.chart_offset,
            settings.tariff,
        )
        if key != self._overview_key:
            points = self.ctrl.store.points(today)
            self.energy_label.setText(f"{total.kwh:.2f}" if points else "—")
            if points:
                self.cost_label.setText(
                    format_cost_rich(total.kwh * settings.tariff, HERO_UNIT_COLOR, 17)
                )
            else:
                self.cost_label.setText("¥ —")
            self.recorded_label.setText(
                "已记录 " + duration(total.recorded_seconds) if points else "尚未开始记录"
            )
            if total.recorded_seconds > 0:
                avg_watts = total.kwh * 3_600_000 / total.recorded_seconds
                self.avg_power_label.setText(
                    '平均功率 <span style="color:#CFD9CA;font-weight:600;">'
                    f"{avg_watts:.1f} W</span>"
                )
            else:
                self.avg_power_label.setText("平均功率 —")
            if points:
                peak_ts, peak_watts = max(points, key=lambda item: item[1])
                self.peak_label.setText(format_watts_rich(peak_watts, HERO_UNIT_COLOR, 15))
                self.peak_time_label.setText(f"出现在 {datetime.fromtimestamp(peak_ts):%H:%M}")
            else:
                self.peak_label.setText("— W")
                self.peak_time_label.setText("暂无记录")

            self.sundial.set_data(today, points, now)
            if self.chart_offset == 0:
                self.chart.set_data(today, points, self.ctrl.store.intervals(today))
            else:
                target = today - timedelta(days=self.chart_offset)
                self.chart.set_data(
                    target,
                    self.ctrl.store.points(target),
                    self.ctrl.store.intervals(target),
                )
            self.bars.set_data(self.ctrl.store.days(today, self.period), today)
            self._overview_key = key
        self.refresh_sensor_rows(settings, fresh)

    def refresh_history_table(self, today, settings):
        key = (
            today,
            day_bounds(today),
            self.ctrl.store.revision,
            settings.tariff,
            self.history_day,
        )
        if key == self._history_table_key:
            return
        self.history_table.blockSignals(True)
        days = list(reversed(self.ctrl.store.days(today, 30)))
        self.history_table.setRowCount(len(days))
        selected = -1
        for i, day in enumerate(days):
            active = day.recorded_seconds > 0
            values = [
                day.day.isoformat(),
                f"{day.kwh:.3f}" if active else "—",
                f"{day.kwh * settings.tariff:.2f}" if active else "—",
                duration(day.recorded_seconds),
                f"{day.peak_watts:.1f}" if active else "—",
            ]
            for j, value in enumerate(values):
                self.history_table.setItem(i, j, QTableWidgetItem(value))
            if day.day == self.history_day:
                selected = i
        if selected >= 0:
            self.history_table.setCurrentCell(selected, 0)
        self.history_table.blockSignals(False)
        self._history_table_key = key

    def refresh_sensor_rows(self, settings, fresh):
        key = (settings.signature, tuple(self.ctrl.sensors), self.ctrl.reading, fresh)
        if key == self._sensor_rows_key:
            return
        self._sensor_rows_key = key
        while self.sensor_rows.count():
            item = self.sensor_rows.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()
        sensors = {sensor.id: sensor for sensor in self.ctrl.sensors}
        keys = list(settings.sensor_ids)
        if settings.overhead_watts:
            keys.append("__overhead__")
        if not keys:
            self.sensor_rows.addWidget(label("选择功率传感器后开始记录", "muted", True))
            return
        for idx, sensor_key in enumerate(keys[:3]):
            sensor = sensors.get(sensor_key)
            text = (
                "额外固定功率"
                if sensor_key == "__overhead__"
                else sensor.label
                if sensor
                else sensor_key
            )
            row = QWidget()
            layout = QVBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(6)
            title = QHBoxLayout()
            name = label(text)
            name.setMinimumWidth(0)
            name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            name.setToolTip(text)
            title.addWidget(name, 1)
            watts = self.ctrl.reading.components.get(sensor_key, 0) if fresh else None
            val_text = format_watts_rich(watts, TEXT_3, 11) if watts is not None else "— W"
            val_label = label(val_text, "sensor-watts")
            title.addWidget(val_label)
            layout.addLayout(title)
            meter = QProgressBar()
            meter.setObjectName("bar-sage" if idx % 2 == 0 else "bar-moss")
            meter.setRange(0, 1000)
            meter.setTextVisible(False)
            meter.setAccessibleName(f"{text} 占当前功率的比例")
            meter.setValue(
                round(watts / self.ctrl.reading.watts * 1000)
                if fresh and self.ctrl.reading.watts > 0
                else 0
            )
            layout.addWidget(meter)
            self.sensor_rows.addWidget(row)
        if len(keys) > 3:
            self.sensor_rows.addWidget(label(f"另有 {len(keys) - 3} 项，见设置", "tertiary"))

    def export_csv(self):
        if self.export_dialog is not None:
            self.export_dialog.raise_()
            self.export_dialog.activateWindow()
            return
        dialog = QFileDialog(self, "导出近 30 天记录")
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setNameFilter("CSV 文件 (*.csv)")
        dialog.setDefaultSuffix("csv")
        dialog.selectFile(str(Path.home() / f"Powerlog-{self.ctrl.clock():%Y%m%d}.csv"))
        dialog.fileSelected.connect(self.export_selected)
        dialog.finished.connect(self.close_export_dialog)
        self.export_dialog = dialog
        # Native Windows save dialogs block QTimers, including the sampling timer.
        dialog.open()

    def close_export_dialog(self, result):
        self.export_dialog.deleteLater()
        self.export_dialog = None

    def export_selected(self, path):
        try:
            self.write_csv(Path(path))
        except (OSError, sqlite3.Error, ValueError) as exc:
            QMessageBox.warning(self, "导出失败", str(exc))
        else:
            QMessageBox.information(self, "已导出", "已保存近 30 天的估算数据。")

    def write_csv(self, path: Path):
        settings = self.ctrl.store.load_settings()
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                ["日期", "耗电量_kWh", "估算电费_元", "已记录_分钟", "峰值_W", "电价_元每kWh"]
            )
            for day in self.ctrl.store.days(self.ctrl.clock().date(), 30):
                active = day.recorded_seconds > 0
                writer.writerow(
                    [
                        day.day.isoformat(),
                        f"{day.kwh:.6f}" if active else "",
                        f"{day.kwh * settings.tariff:.4f}" if active else "",
                        f"{day.recorded_seconds / 60:.2f}",
                        f"{day.peak_watts:g}" if active else "",
                        settings.tariff,
                    ]
                )

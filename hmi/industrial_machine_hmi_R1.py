import sys
import random
import sqlite3
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QComboBox, QDoubleSpinBox, QSpinBox,
    QGroupBox, QMessageBox, QProgressBar
)


# ============================================================
# STYLE
# ============================================================
APP_STYLE = """
QMainWindow, QWidget {
    background: #F3F6FA;
    color: #1F2937;
    font-family: "Segoe UI";
    font-size: 10pt;
}
QFrame#Sidebar {
    background: #17263C;
    border: none;
}
QLabel#Brand {
    color: white;
    font-size: 17pt;
    font-weight: 700;
    padding: 14px 8px;
}
QLabel#SideCaption {
    color: #8FA3BC;
    font-size: 8pt;
    font-weight: 700;
    padding: 12px 12px 4px 12px;
}
QPushButton#NavButton {
    color: #D5DFEA;
    background: transparent;
    border: none;
    text-align: left;
    padding: 13px 16px;
    border-radius: 7px;
    font-size: 10pt;
}
QPushButton#NavButton:hover { background: #263B57; }
QPushButton#NavButton:checked {
    background: #2878D0;
    color: white;
    font-weight: 700;
}
QLabel#PageTitle {
    color: #17263C;
    font-size: 21pt;
    font-weight: 700;
}
QLabel#SubTitle { color: #718096; }
QFrame#Card, QGroupBox {
    background: white;
    border: 1px solid #E1E8F0;
    border-radius: 10px;
}
QGroupBox {
    margin-top: 12px;
    padding: 16px 12px 12px 12px;
    font-weight: 700;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 5px;
    color: #334155;
}
QLabel#CardTitle { color: #718096; font-size: 9pt; }
QLabel#CardValue { color: #17263C; font-size: 23pt; font-weight: 700; }
QLabel#SectionTitle { color: #24364B; font-size: 12pt; font-weight: 700; }
QLabel#StatusGood {
    color: #087443; background: #E6F7EF; padding: 5px 10px;
    border-radius: 12px; font-weight: 700;
}
QLabel#StatusWarn {
    color: #A45A00; background: #FFF3D8; padding: 5px 10px;
    border-radius: 12px; font-weight: 700;
}
QLabel#StatusBad {
    color: #B42318; background: #FEECEB; padding: 5px 10px;
    border-radius: 12px; font-weight: 700;
}
QPushButton {
    background: #2878D0;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 9px 15px;
    font-weight: 600;
}
QPushButton:hover { background: #1D65B4; }
QPushButton:disabled { background: #B8C4D1; color: #F5F7FA; }
QPushButton#Secondary {
    background: #E8EEF5; color: #34465C;
}
QPushButton#Secondary:hover { background: #D8E2ED; }
QPushButton#Danger { background: #C83C3C; }
QPushButton#Danger:hover { background: #A92D2D; }
QPushButton#Success { background: #168454; }
QPushButton#Success:hover { background: #106A42; }
QTableWidget {
    background: white;
    alternate-background-color: #F7F9FC;
    border: 1px solid #E1E8F0;
    border-radius: 7px;
    gridline-color: #E8EDF3;
    selection-background-color: #DCEBFA;
    selection-color: #17263C;
}
QHeaderView::section {
    background: #EDF2F7;
    color: #40536A;
    border: none;
    border-bottom: 1px solid #DCE4ED;
    padding: 9px;
    font-weight: 700;
}
QComboBox, QSpinBox, QDoubleSpinBox {
    background: white;
    border: 1px solid #CBD5E1;
    border-radius: 5px;
    padding: 7px;
    min-height: 22px;
}
QProgressBar {
    background: #E8EEF5;
    border: none;
    border-radius: 5px;
    text-align: center;
    height: 12px;
}
QProgressBar::chunk { background: #2878D0; border-radius: 5px; }
"""


DB_PATH = Path(__file__).with_name("machine_hmi_log.db")


def make_card(title, value, unit="", accent="#2878D0"):
    frame = QFrame()
    frame.setObjectName("Card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(5)

    title_label = QLabel(title)
    title_label.setObjectName("CardTitle")
    value_label = QLabel(str(value) + (f" {unit}" if unit else ""))
    value_label.setObjectName("CardValue")
    value_label.setStyleSheet(f"color: {accent};")
    layout.addWidget(title_label)
    layout.addWidget(value_label)
    layout.addStretch()
    return frame, value_label


def make_status(text, kind="good"):
    label = QLabel(text)
    label.setAlignment(Qt.AlignCenter)
    label.setObjectName({
        "good": "StatusGood",
        "warn": "StatusWarn",
        "bad": "StatusBad"
    }.get(kind, "StatusGood"))
    return label


def make_page_header(title, subtitle):
    box = QVBoxLayout()
    title_label = QLabel(title)
    title_label.setObjectName("PageTitle")
    sub_label = QLabel(subtitle)
    sub_label.setObjectName("SubTitle")
    box.addWidget(title_label)
    box.addWidget(sub_label)
    return box


# ============================================================
# PAGE 1 - MACHINE OVERVIEW
# ============================================================
class OverviewPage(QWidget):
    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(18)
        root.addLayout(make_page_header(
            "Machine Overview",
            "Tổng quan trạng thái và thông số vận hành của máy"
        ))

        top = QHBoxLayout()
        self.temp_card, self.temp_value = make_card("NHIỆT ĐỘ", "32.5", "°C", "#2878D0")
        self.press_card, self.press_value = make_card("ÁP SUẤT KHÍ", "0.58", "MPa", "#168454")
        self.speed_card, self.speed_value = make_card("TỐC ĐỘ MOTOR", "1,200", "rpm", "#805AD5")
        self.count_card, self.count_value = make_card("SẢN LƯỢNG", "1,248", "pcs", "#D97706")
        for card in (self.temp_card, self.press_card, self.speed_card, self.count_card):
            top.addWidget(card)
        root.addLayout(top)

        mid = QHBoxLayout()
        machine_group = QGroupBox("MACHINE STATUS")
        mg = QGridLayout(machine_group)
        mg.setHorizontalSpacing(20)
        mg.setVerticalSpacing(18)

        self.machine_status = make_status("RUNNING", "good")
        self.mode_status = make_status("AUTO MODE", "good")
        self.cylinder_status = make_status("CYLINDER HOME", "good")
        self.motor_status = make_status("MOTOR RUN", "good")
        for row, (name, status) in enumerate([
            ("Machine", self.machine_status),
            ("Operation Mode", self.mode_status),
            ("Cylinder", self.cylinder_status),
            ("Motor", self.motor_status),
        ]):
            name_label = QLabel(name)
            name_label.setStyleSheet("color:#64748B; font-weight:600;")
            mg.addWidget(name_label, row, 0)
            mg.addWidget(status, row, 1)

        process_group = QGroupBox("PRODUCTION PROGRESS")
        pg = QVBoxLayout(process_group)
        self.progress_text = QLabel("Production target: 1,248 / 2,000 pcs")
        self.progress = QProgressBar()
        self.progress.setRange(0, 2000)
        self.progress.setValue(1248)
        self.progress.setFormat("%p%")
        pg.addWidget(self.progress_text)
        pg.addWidget(self.progress)
        pg.addSpacing(10)
        pg.addWidget(QLabel("Current recipe: RECIPE_01"))
        pg.addWidget(QLabel("Cycle time: 3.2 s"))
        pg.addWidget(QLabel("Shift: DAY SHIFT"))
        pg.addStretch()

        mid.addWidget(machine_group, 1)
        mid.addWidget(process_group, 1)
        root.addLayout(mid)

        note = QLabel("DEMO MODE  •  Dữ liệu đang được mô phỏng, chưa kết nối PLC")
        note.setStyleSheet("color:#8A5A00; background:#FFF3D8; padding:10px; border-radius:6px;")
        root.addWidget(note)
        root.addStretch()

    def update_data(self, data):
        """Cập nhật Overview bằng cùng dữ liệu mà Data Logger vừa mô phỏng."""
        self.temp_value.setText(f"{data['temperature']:.2f} °C")
        self.press_value.setText(f"{data['pressure']:.2f} MPa")
        self.speed_value.setText(f"{data['speed']:,} rpm")
        self.count_value.setText(f"{data['production']:,} pcs")
        self.progress.setValue(min(data['production'], self.progress.maximum()))
        self.progress_text.setText(
            f"Production target: {data['production']:,} / {self.progress.maximum():,} pcs"
        )
        self.machine_status.setText(data['machine_state'])
        self.machine_status.setStyleSheet(
            "color:#087443; background:#E6F7EF; padding:5px 10px; border-radius:12px; font-weight:700;"
            if data['machine_state'] == "RUN" else
            "color:#A45A00; background:#FFF3D8; padding:5px 10px; border-radius:12px; font-weight:700;"
        )

    def update_values(self):
        # Giữ nguyên phương thức để tiện mở rộng; dữ liệu thực tế được đẩy từ Data Logger.
        pass


# ============================================================
# PAGE 2 - ALARM
# ============================================================
class AlarmPage(QWidget):
    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(15)
        root.addLayout(make_page_header(
            "Alarm History",
            "Theo dõi, xác nhận và tra cứu cảnh báo của máy"
        ))

        summary = QHBoxLayout()
        self.active_card, self.active_value = make_card("ACTIVE ALARMS", "2", "alarms", "#C83C3C")
        self.total_card, self.total_value = make_card("TOTAL TODAY", "5", "alarms", "#2878D0")
        self.unack_card, self.unack_value = make_card("UNACKNOWLEDGED", "1", "alarms", "#D97706")
        for card in (self.active_card, self.total_card, self.unack_card):
            summary.addWidget(card)
        root.addLayout(summary)

        toolbar = QHBoxLayout()
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["All alarms", "Active", "Acknowledged"])
        self.filter_combo.currentTextChanged.connect(self.apply_filter)
        toolbar.addWidget(QLabel("Filter:"))
        toolbar.addWidget(self.filter_combo)
        toolbar.addStretch()
        ack_button = QPushButton("Acknowledge selected")
        ack_button.clicked.connect(self.acknowledge_selected)
        ack_all_button = QPushButton("Acknowledge all")
        ack_all_button.setObjectName("Secondary")
        ack_all_button.clicked.connect(self.acknowledge_all)
        clear_button = QPushButton("Clear history")
        clear_button.setObjectName("Danger")
        clear_button.clicked.connect(self.clear_history)
        toolbar.addWidget(ack_button)
        toolbar.addWidget(ack_all_button)
        toolbar.addWidget(clear_button)
        root.addLayout(toolbar)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([
            "Time", "Alarm Code", "Severity", "Alarm Message", "Status", "Acknowledge"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        root.addWidget(self.table)

        self.alarms = [
            [datetime.now().strftime("%H:%M:%S"), "ALM-001", "Warning", "Air pressure is low", "Active", "No"],
            [datetime.now().strftime("%H:%M:%S"), "ALM-014", "Error", "Cylinder A forward timeout", "Active", "No"],
            [datetime.now().strftime("%H:%M:%S"), "ALM-022", "Warning", "Motor temperature high", "Cleared", "Yes"],
            [datetime.now().strftime("%H:%M:%S"), "ALM-030", "Info", "Production target reached", "Cleared", "Yes"],
            [datetime.now().strftime("%H:%M:%S"), "ALM-006", "Warning", "Safety door opened", "Cleared", "Yes"],
        ]
        self.refresh_table()

    def refresh_table(self):
        self.table.setRowCount(0)
        mode = self.filter_combo.currentText()
        for alarm in self.alarms:
            if mode == "Active" and alarm[4] != "Active":
                continue
            if mode == "Acknowledged" and alarm[5] != "Yes":
                continue
            row = self.table.rowCount()
            self.table.insertRow(row)
            for col, value in enumerate(alarm):
                item = QTableWidgetItem(value)
                if col == 2:
                    item.setForeground(Qt.darkRed if value == "Error" else Qt.darkYellow)
                if col == 4 and value == "Active":
                    item.setForeground(Qt.red)
                self.table.setItem(row, col, item)

        active = sum(1 for a in self.alarms if a[4] == "Active")
        unack = sum(1 for a in self.alarms if a[5] == "No")
        self.active_value.setText(str(active))
        self.total_value.setText(str(len(self.alarms)))
        self.unack_value.setText(str(unack))

    def apply_filter(self):
        self.refresh_table()

    def acknowledge_selected(self):
        rows = sorted({idx.row() for idx in self.table.selectionModel().selectedRows()})
        if not rows:
            QMessageBox.information(self, "Alarm", "Hãy chọn ít nhất một alarm.")
            return
        # Map visible rows back to alarm records using the alarm code.
        selected_codes = {self.table.item(r, 1).text() for r in rows}
        for alarm in self.alarms:
            if alarm[1] in selected_codes:
                alarm[5] = "Yes"
        self.refresh_table()

    def acknowledge_all(self):
        for alarm in self.alarms:
            alarm[5] = "Yes"
        self.refresh_table()

    def clear_history(self):
        reply = QMessageBox.question(
            self, "Confirm", "Xóa toàn bộ lịch sử alarm mô phỏng?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.alarms.clear()
            self.refresh_table()


# ============================================================
# PAGE 3 - MANUAL CONTROL
# ============================================================
class ManualPage(QWidget):
    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(16)
        root.addLayout(make_page_header(
            "Manual Control",
            "Điều khiển thủ công Cylinder và Motor (chỉ mô phỏng)"
        ))

        warning = QLabel(
            "LƯU Ý: Đây là nút mô phỏng giao diện. Không kết nối PLC và không điều khiển thiết bị thật."
        )
        warning.setStyleSheet("color:#9A5B00; background:#FFF3D8; padding:10px; border-radius:6px;")
        root.addWidget(warning)

        row = QHBoxLayout()
        cylinder_group = QGroupBox("CYLINDER CONTROL")
        cg = QVBoxLayout(cylinder_group)
        self.cyl_state = make_status("AT HOME POSITION", "good")
        self.cyl_feedback = QLabel("Home sensor: ON     Forward sensor: OFF")
        self.cyl_feedback.setStyleSheet("color:#64748B;")
        cg.addWidget(QLabel("Cylinder A"))
        cg.addWidget(self.cyl_state)
        cg.addWidget(self.cyl_feedback)
        btns = QHBoxLayout()
        self.extend_btn = QPushButton("EXTEND  →")
        self.extend_btn.setObjectName("Success")
        self.extend_btn.clicked.connect(lambda: self.set_cylinder(True))
        self.retract_btn = QPushButton("←  RETRACT")
        self.retract_btn.setObjectName("Secondary")
        self.retract_btn.clicked.connect(lambda: self.set_cylinder(False))
        btns.addWidget(self.extend_btn)
        btns.addWidget(self.retract_btn)
        cg.addLayout(btns)
        cg.addStretch()

        motor_group = QGroupBox("MOTOR CONTROL")
        mot = QVBoxLayout(motor_group)
        self.motor_state = make_status("STOPPED", "warn")
        mot.addWidget(QLabel("Motor 1"))
        mot.addWidget(self.motor_state)
        self.motor_speed = QSpinBox()
        self.motor_speed.setRange(0, 3000)
        self.motor_speed.setValue(1200)
        self.motor_speed.setSuffix(" rpm")
        mot.addWidget(QLabel("Speed reference"))
        mot.addWidget(self.motor_speed)
        motor_buttons = QHBoxLayout()
        start = QPushButton("START")
        start.setObjectName("Success")
        start.clicked.connect(self.start_motor)
        stop = QPushButton("STOP")
        stop.setObjectName("Danger")
        stop.clicked.connect(self.stop_motor)
        motor_buttons.addWidget(start)
        motor_buttons.addWidget(stop)
        mot.addLayout(motor_buttons)
        mot.addStretch()

        row.addWidget(cylinder_group, 1)
        row.addWidget(motor_group, 1)
        root.addLayout(row)

        interlock_group = QGroupBox("INTERLOCK STATUS (DEMO)")
        ig = QGridLayout(interlock_group)
        self.interlocks = []
        for i, text in enumerate([
            "Emergency stop released",
            "Safety door closed",
            "Air pressure OK",
            "Servo ready",
        ]):
            state = make_status("OK", "good")
            ig.addWidget(QLabel(text), i // 2, (i % 2) * 2)
            ig.addWidget(state, i // 2, (i % 2) * 2 + 1)
            self.interlocks.append(state)
        root.addWidget(interlock_group)
        root.addStretch()

    def set_cylinder(self, extend):
        if extend:
            self.cyl_state.setText("AT FORWARD POSITION")
            self.cyl_state.setObjectName("StatusGood")
            self.cyl_feedback.setText("Home sensor: OFF     Forward sensor: ON")
        else:
            self.cyl_state.setText("AT HOME POSITION")
            self.cyl_feedback.setText("Home sensor: ON     Forward sensor: OFF")
        self.cyl_state.setStyleSheet(
            "color:#087443; background:#E6F7EF; padding:5px 10px; border-radius:12px; font-weight:700;"
        )

    def start_motor(self):
        if self.motor_speed.value() <= 0:
            QMessageBox.warning(self, "Motor", "Speed reference phải lớn hơn 0.")
            return
        self.motor_state.setText(f"RUNNING  •  {self.motor_speed.value()} rpm")
        self.motor_state.setStyleSheet(
            "color:#087443; background:#E6F7EF; padding:5px 10px; border-radius:12px; font-weight:700;"
        )

    def stop_motor(self):
        self.motor_state.setText("STOPPED")
        self.motor_state.setStyleSheet(
            "color:#A45A00; background:#FFF3D8; padding:5px 10px; border-radius:12px; font-weight:700;"
        )


# ============================================================
# PAGE 4 - SETTINGS
# ============================================================
class SettingsPage(QWidget):
    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(16)
        root.addLayout(make_page_header(
            "Machine Settings",
            "Cài đặt thông số công nghệ và giới hạn vận hành"
        ))

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(12)

        self.fields = {}

        def add_double(key, label, value, minimum, maximum, step, suffix):
            box = QGroupBox(label)
            layout = QVBoxLayout(box)
            widget = QDoubleSpinBox()
            widget.setRange(minimum, maximum)
            widget.setDecimals(2)
            widget.setSingleStep(step)
            widget.setValue(value)
            widget.setSuffix(suffix)
            layout.addWidget(widget)
            self.fields[key] = widget
            return box

        def add_int(key, label, value, minimum, maximum, suffix=""):
            box = QGroupBox(label)
            layout = QVBoxLayout(box)
            widget = QSpinBox()
            widget.setRange(minimum, maximum)
            widget.setValue(value)
            widget.setSuffix(suffix)
            layout.addWidget(widget)
            self.fields[key] = widget
            return box

        grid.addWidget(add_double("motor_speed", "Motor speed setpoint", 1200, 0, 3000, 50, " rpm"), 0, 0)
        grid.addWidget(add_double("air_pressure", "Air pressure setpoint", 0.60, 0, 1.00, 0.01, " MPa"), 0, 1)
        grid.addWidget(add_double("temperature_limit", "Temperature limit", 60, 0, 150, 1, " °C"), 1, 0)
        grid.addWidget(add_double("cylinder_delay", "Cylinder timeout", 3.0, 0.1, 30, 0.1, " s"), 1, 1)
        grid.addWidget(add_int("target", "Production target", 2000, 1, 100000, " pcs"), 2, 0)
        grid.addWidget(add_int("cycle_time", "Cycle time target", 3200, 100, 60000, " ms"), 2, 1)
        root.addLayout(grid)

        recipe_group = QGroupBox("RECIPE")
        recipe_layout = QHBoxLayout(recipe_group)
        recipe_layout.addWidget(QLabel("Active recipe"))
        self.recipe = QComboBox()
        self.recipe.addItems(["RECIPE_01", "RECIPE_02", "RECIPE_03"])
        recipe_layout.addWidget(self.recipe)
        recipe_layout.addStretch()
        root.addWidget(recipe_group)

        buttons = QHBoxLayout()
        buttons.addStretch()
        load_btn = QPushButton("Load default")
        load_btn.setObjectName("Secondary")
        load_btn.clicked.connect(self.load_defaults)
        save_btn = QPushButton("Save settings")
        save_btn.setObjectName("Success")
        save_btn.clicked.connect(self.save_settings)
        buttons.addWidget(load_btn)
        buttons.addWidget(save_btn)
        root.addLayout(buttons)
        root.addStretch()

        info = QLabel("Các giá trị chỉ lưu trong phiên chạy demo; chưa ghi xuống PLC hoặc file cấu hình.")
        info.setStyleSheet("color:#64748B;")
        root.addWidget(info)

    def load_defaults(self):
        defaults = {
            "motor_speed": 1200,
            "air_pressure": 0.60,
            "temperature_limit": 60,
            "cylinder_delay": 3.0,
            "target": 2000,
            "cycle_time": 3200,
        }
        for key, value in defaults.items():
            self.fields[key].setValue(value)
        self.recipe.setCurrentIndex(0)

    def save_settings(self):
        values = "\n".join(
            f"{key}: {widget.value()}" for key, widget in self.fields.items()
        )
        QMessageBox.information(
            self, "Settings saved (demo)",
            "Đã nhận các thông số cài đặt trong phiên demo:\n\n" + values +
            f"\nRecipe: {self.recipe.currentText()}"
        )


# ============================================================
# PAGE 5 - PLC SIMULATION & DATA LOGGER
# ============================================================
class DataLoggerPage(QWidget):
    """Mô phỏng dữ liệu PLC, hiển thị realtime và lưu lịch sử vào SQLite."""

    def __init__(self, on_data_update=None, on_connection_change=None):
        super().__init__()
        self.on_data_update = on_data_update
        self.on_connection_change = on_connection_change
        self.connection_ok = False
        self.is_logging = False
        self.sample_count = 0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.read_plc_data)
        self.init_database()
        self.build_ui()
        self.load_recent_records()

    def init_database(self):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS machine_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    temperature REAL NOT NULL,
                    pressure REAL NOT NULL,
                    speed INTEGER NOT NULL,
                    machine_state TEXT NOT NULL,
                    production INTEGER NOT NULL
                )
            """)

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(14)
        root.addLayout(make_page_header(
            "PLC Simulation & Data Logger",
            "Mô phỏng dữ liệu PLC, giám sát realtime và lưu trữ lịch sử bằng SQLite"
        ))

        warning = QLabel(
            "SIMULATION MODE  •  Dữ liệu được tạo ngẫu nhiên, chưa đọc/ghi PLC thật."
        )
        warning.setStyleSheet(
            "color:#8A5A00; background:#FFF3D8; padding:9px; border-radius:6px;"
        )
        root.addWidget(warning)

        control_group = QGroupBox("PLC CONNECTION & LOGGER CONTROL")
        controls = QHBoxLayout(control_group)
        self.connection_label = make_status("PLC DISCONNECTED", "warn")
        controls.addWidget(self.connection_label)
        controls.addStretch()
        controls.addWidget(QLabel("Read cycle:"))
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 3600)
        self.interval_spin.setValue(3)
        self.interval_spin.setSuffix(" s")
        controls.addWidget(self.interval_spin)

        self.connect_btn = QPushButton("Connect Simulation")
        self.connect_btn.clicked.connect(self.toggle_connection)
        controls.addWidget(self.connect_btn)
        self.start_btn = QPushButton("Start Logging")
        self.start_btn.setObjectName("Success")
        self.start_btn.setEnabled(False)
        self.start_btn.clicked.connect(self.start_logging)
        controls.addWidget(self.start_btn)
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("Danger")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_logging)
        controls.addWidget(self.stop_btn)
        root.addWidget(control_group)

        cards = QHBoxLayout()
        self.temp_card, self.temp_value = make_card("TEMPERATURE", "--.--", "°C", "#2878D0")
        self.press_card, self.pressure_value = make_card("AIR PRESSURE", "--.--", "MPa", "#168454")
        self.speed_card, self.speed_value = make_card("MOTOR SPEED", "----", "rpm", "#805AD5")
        self.state_card, self.state_value = make_card("MACHINE STATE", "OFFLINE", "", "#D97706")
        for card in (self.temp_card, self.press_card, self.speed_card, self.state_card):
            cards.addWidget(card)
        root.addLayout(cards)

        table_group = QGroupBox("DATA LOG HISTORY")
        table_layout = QVBoxLayout(table_group)
        table_header = QHBoxLayout()
        self.count_label = QLabel("0 records in this session")
        self.count_label.setStyleSheet("color:#64748B;")
        table_header.addWidget(self.count_label)
        table_header.addStretch()
        self.db_label = QLabel(f"Database: {DB_PATH.name}")
        self.db_label.setStyleSheet("color:#64748B;")
        table_header.addWidget(self.db_label)
        table_layout.addLayout(table_header)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([
            "Timestamp", "Temperature (°C)", "Pressure (MPa)",
            "Speed (rpm)", "Machine state", "Production (pcs)"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setMinimumHeight(220)
        table_layout.addWidget(self.table)
        root.addWidget(table_group, 1)

        footer = QHBoxLayout()
        self.status_label = QLabel("Ready. Connect simulation to begin.")
        self.status_label.setStyleSheet("color:#64748B;")
        footer.addWidget(self.status_label)
        footer.addStretch()
        clear_view_btn = QPushButton("Clear table view")
        clear_view_btn.setObjectName("Secondary")
        clear_view_btn.clicked.connect(self.clear_table_view)
        footer.addWidget(clear_view_btn)
        root.addLayout(footer)

    def toggle_connection(self):
        self.connection_ok = not self.connection_ok
        if self.connection_ok:
            self.connection_label.setText("PLC CONNECTED (SIMULATION)")
            self.connection_label.setStyleSheet(
                "color:#087443; background:#E6F7EF; padding:5px 10px; border-radius:12px; font-weight:700;"
            )
            self.connect_btn.setText("Disconnect")
            self.start_btn.setEnabled(True)
            self.status_label.setText("Simulation connected. Ready to log data.")
        else:
            self.stop_logging()
            self.connection_label.setText("PLC DISCONNECTED")
            self.connection_label.setStyleSheet(
                "color:#A45A00; background:#FFF3D8; padding:5px 10px; border-radius:12px; font-weight:700;"
            )
            self.connect_btn.setText("Connect Simulation")
            self.start_btn.setEnabled(False)
            self.status_label.setText("Simulation disconnected.")
        if self.on_connection_change:
            self.on_connection_change(self.connection_ok)

    def start_logging(self):
        if not self.connection_ok:
            return
        self.timer.start(self.interval_spin.value() * 1000)
        self.is_logging = True
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.interval_spin.setEnabled(False)
        self.status_label.setText("Reading simulated PLC data and saving to SQLite...")
        # Lấy một mẫu ngay khi nhấn Start, không cần chờ hết chu kỳ đầu tiên.
        self.read_plc_data()

    def stop_logging(self):
        self.timer.stop()
        self.is_logging = False
        self.start_btn.setEnabled(self.connection_ok)
        self.stop_btn.setEnabled(False)
        self.interval_spin.setEnabled(True)
        if hasattr(self, "status_label"):
            self.status_label.setText("Logging stopped.")

    def read_plc_data(self):
        # TODO: Thay phần sinh dữ liệu giả bằng hàm đọc MX Component khi kết nối PLC thật.
        temperature = round(random.uniform(28.0, 35.0), 2)
        pressure = round(random.uniform(0.52, 0.65), 2)
        speed = random.randint(1150, 1550)
        machine_state = random.choices(["RUN", "IDLE"], weights=[8, 2])[0]
        production = random.randint(1200, 1300)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        data = {
            "timestamp": now,
            "temperature": temperature,
            "pressure": pressure,
            "speed": speed,
            "machine_state": machine_state,
            "production": production,
        }

        try:
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute(
                    """INSERT INTO machine_log
                       (timestamp, temperature, pressure, speed, machine_state, production)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (now, temperature, pressure, speed, machine_state, production)
                )
        except sqlite3.Error as exc:
            self.status_label.setText(f"Database error: {exc}")
            return

        self.temp_value.setText(f"{temperature:.2f} °C")
        self.pressure_value.setText(f"{pressure:.2f} MPa")
        self.speed_value.setText(f"{speed:,} rpm")
        self.state_value.setText(machine_state)
        self.state_value.setStyleSheet(
            "color:#087443;" if machine_state == "RUN" else "color:#A45A00;"
        )

        row = self.table.rowCount()
        self.table.insertRow(row)
        values = [now, f"{temperature:.2f}", f"{pressure:.2f}", str(speed), machine_state, str(production)]
        for col, value in enumerate(values):
            self.table.setItem(row, col, QTableWidgetItem(value))
        self.table.scrollToBottom()

        self.sample_count += 1
        self.count_label.setText(f"{self.sample_count} records in this session")
        self.status_label.setText(f"Last sample saved at {now}")
        if self.on_data_update:
            self.on_data_update(data)

    def load_recent_records(self):
        """Nạp tối đa 100 bản ghi mới nhất từ SQLite khi mở trang."""
        try:
            with sqlite3.connect(DB_PATH) as conn:
                rows = conn.execute(
                    """SELECT timestamp, temperature, pressure, speed, machine_state, production
                       FROM machine_log ORDER BY id DESC LIMIT 100"""
                ).fetchall()
        except sqlite3.Error as exc:
            self.status_label.setText(f"Cannot load database: {exc}")
            return
        for record in reversed(rows):
            row = self.table.rowCount()
            self.table.insertRow(row)
            for col, value in enumerate(record):
                text = f"{value:.2f}" if isinstance(value, float) else str(value)
                self.table.setItem(row, col, QTableWidgetItem(text))

    def clear_table_view(self):
        """Chỉ xóa bảng trên giao diện, không xóa dữ liệu trong SQLite."""
        self.table.setRowCount(0)
        self.sample_count = 0
        self.count_label.setText("0 records in this session / view")
        self.status_label.setText("Table view cleared. SQLite database is unchanged.")

    def closeEvent(self, event):
        self.timer.stop()
        super().closeEvent(event)


# ============================================================
# MAIN WINDOW
# ============================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Industrial Machine HMI - PySide6 Demo")
        self.resize(1440, 900)
        self.setMinimumSize(1100, 720)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(235)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 12, 14, 18)
        side_layout.setSpacing(7)

        brand = QLabel("MACHINE HMI")
        brand.setObjectName("Brand")
        side_layout.addWidget(brand)
        caption = QLabel("MAIN MENU")
        caption.setObjectName("SideCaption")
        side_layout.addWidget(caption)

        self.stack = QStackedWidget()
        self.pages = [
            OverviewPage(),
            AlarmPage(),
            ManualPage(),
            SettingsPage(),
        ]
        self.data_logger_page = DataLoggerPage(
            on_data_update=self.pages[0].update_data,
            on_connection_change=self.update_connection_status,
        )
        self.pages.append(self.data_logger_page)
        for page in self.pages:
            self.stack.addWidget(page)

        self.nav_buttons = []
        nav_items = [
            ("▦   Machine Overview", 0),
            ("⚠   Alarm History", 1),
            ("⇄   Manual Control", 2),
            ("⚙   Machine Settings", 3),
            ("▤   Simulation & Logger", 4),
        ]
        for label, index in nav_items:
            button = QPushButton(label)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.change_page(i))
            side_layout.addWidget(button)
            self.nav_buttons.append(button)

        side_layout.addStretch()
        side_info = QLabel("HMI DEMO v1.0\nSimulation mode")
        side_info.setStyleSheet("color:#8FA3BC; padding:10px;")
        side_layout.addWidget(side_info)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        topbar = QFrame()
        topbar.setStyleSheet("background:white; border-bottom:1px solid #E1E8F0;")
        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(24, 12, 24, 12)
        machine_name = QLabel("AUTOMATIC ASSEMBLY MACHINE")
        machine_name.setStyleSheet("font-weight:700; color:#334155;")
        top_layout.addWidget(machine_name)
        top_layout.addStretch()
        self.connection_label = make_status("PLC: DISCONNECTED", "warn")
        top_layout.addWidget(self.connection_label)
        self.clock_label = QLabel("--:--:--")
        self.clock_label.setStyleSheet("color:#64748B; padding-left:15px;")
        top_layout.addWidget(self.clock_label)

        content_layout.addWidget(topbar)
        content_layout.addWidget(self.stack, 1)
        main_layout.addWidget(sidebar)
        main_layout.addWidget(content, 1)

        self.change_page(0)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock_and_demo)
        self.timer.start(1000)

    def change_page(self, index):
        self.stack.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)

    def update_clock_and_demo(self):
        self.clock_label.setText(datetime.now().strftime("%d-%m-%Y  %H:%M:%S"))

    def update_connection_status(self, connected):
        if connected:
            self.connection_label.setText("PLC: SIMULATION CONNECTED")
            self.connection_label.setStyleSheet(
                "color:#087443; background:#E6F7EF; padding:5px 10px; border-radius:12px; font-weight:700;"
            )
        else:
            self.connection_label.setText("PLC: DISCONNECTED")
            self.connection_label.setStyleSheet(
                "color:#A45A00; background:#FFF3D8; padding:5px 10px; border-radius:12px; font-weight:700;"
            )


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

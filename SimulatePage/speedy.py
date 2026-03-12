from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QSlider,
    QPushButton, QHBoxLayout, QGridLayout, QLineEdit, QSizePolicy  , QGraphicsDropShadowEffect 
) 
from PyQt6.QtCore import Qt  
from PyQt6.QtGui import QFont , QColor

class SpeedControl(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Speed Control UI")
        self.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A1225, stop:1 #182440);
            border: 1px solid #0077AA;
            border-radius: 10px;
        """)

        # Add shadow to the widget
        widget_shadow = QGraphicsDropShadowEffect()
        widget_shadow.setBlurRadius(20)
        widget_shadow.setColor(QColor(0, 100, 255, 100))
        widget_shadow.setOffset(0, 0)
        self.setGraphicsEffect(widget_shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        title = QLabel("Simulation\nSpeed")
        title.setFont(QFont("Arial", 12, weight=QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        title.setStyleSheet("color: #00EAFF; background: transparent; border: none;")

        # Add glow effect to title
        title_glow = QGraphicsDropShadowEffect()
        title_glow.setBlurRadius(15)
        title_glow.setColor(QColor(0, 180, 255, 180))
        title_glow.setOffset(0, 0)
        title.setGraphicsEffect(title_glow)
        layout.addWidget(title)

        self.slider = QSlider(Qt.Orientation.Vertical)
        self.slider.setRange(10, 200)
        self.slider.setValue(1)
        self.slider.setTickInterval(10)
        self.slider.setSingleStep(1)
        self.slider.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.slider.setMinimumHeight(200)

        self.slider.setStyleSheet("""
            QSlider {
                background: transparent;
                border: none;
            }
            QSlider::groove:vertical {
                background: qlineargradient(x1:0.5, y1:0, x2:0.5, y2:1, 
                            stop:0 #000B19, stop:1 #0A1835);
                width: 5px;
                border-radius: 1px;
                border: none;
            }
            QSlider::handle:vertical {
                background: rgba(0, 238, 255, 0.8);
                border: none;
                height: 8px;
                width: 8px;
                border-radius: 4px;
                margin: 0px -2px;
            }
            QSlider::sub-page:vertical {
                background: transparent;
            }
            QSlider::add-page:vertical {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 #00A1FF, stop:1 #00446E);
                border-radius: 1px;
            }
        """)

        self.slider.valueChanged.connect(self.update_speed_label)
        layout.addWidget(self.slider, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.value_label = QLabel("15.6x")
        self.value_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.value_label.setStyleSheet("color: #00EAFF;")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        glow_effect = QGraphicsDropShadowEffect()
        glow_effect.setBlurRadius(10)
        glow_effect.setColor(QColor(0, 200, 255, 160))
        glow_effect.setOffset(0, 0)
        self.value_label.setGraphicsEffect(glow_effect)

        layout.addWidget(self.value_label)

        self.preset_buttons = ["1.0x", "3.0x", "5.0x", "10x", "15x", "20x"]
        grid = QGridLayout()
        for i, label in enumerate(self.preset_buttons):
            btn = QPushButton(label)
            btn.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 #0A1429, stop:1 #172D56);
                    color: #00DBFF;
                    border: 1px solid #00AAFF;
                    border-radius: 5px;
                    padding: 5px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 #1C325D, stop:1 #254680);
                    border: 1px solid #00EEFF;
                    color: #70FFFF;
                }
                QPushButton:pressed {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 #001342, stop:1 #0A2756);
                }
            """)
            btn.clicked.connect(self.handle_preset_click)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            grid.addWidget(btn, i // 2, i % 2)
        layout.addLayout(grid)

        custom = QPushButton("CUSTOM")
        custom.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #00C8FF;
                font-weight: bold;
                border: none;
                text-decoration: none;
            }
            QPushButton:hover {
                color: #70FFFF;
            }
        """)
        custom_row = QHBoxLayout()
        custom_row.addWidget(custom)

        self.custom_input = QLineEdit("15.6")
        self.custom_input.setFont(QFont("Arial", 10))
        self.custom_input.setStyleSheet("""
            color: #00EAFF;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #0A1429, stop:1 #172D56);
            border: none;
            padding: 4px 6px;
            border-radius: 5px;
            selection-background-color: #005599;
        """)

        input_glow = QGraphicsDropShadowEffect()
        input_glow.setBlurRadius(8)
        input_glow.setColor(QColor(0, 150, 255, 120))
        input_glow.setOffset(0, 0)
        self.custom_input.setGraphicsEffect(input_glow)

        self.custom_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.custom_input.returnPressed.connect(self.apply_custom_speed)
        custom_row.addWidget(self.custom_input)

        layout.addLayout(custom_row)
        self.update_speed_label()


    def update_speed_label(self):
        speed = self.slider.value() / 10.0
        self.value_label.setText(f"{speed:.1f}x")
        self.custom_input.setText(f"{speed:.1f}")

    def handle_preset_click(self):
        label = self.sender().text().replace("x", "")
        speed = float(label)
        self.slider.setValue(int(speed * 10))

    def apply_custom_speed(self):
        try:
            speed = float(self.custom_input.text())
            if speed < 1.0:
                speed = 1.0
            elif speed > 20.0:
                speed = 20.0
            self.slider.setValue(int(speed * 10))
        except ValueError:
            print("❌ Invalid input: please enter a number")

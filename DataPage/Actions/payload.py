from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QSlider, QGroupBox, QSizePolicy
)
from PyQt6.QtCore import Qt
import sys

# === Custom Color Palette ===
COLORS = {
    "black": "#000000",
    "white": "#ffffff",
    "cyan": "#00ffff",
    "dark_gray": "#050505",
    "cyan_20": "rgba(0,255,255,0.2)",
    "cyan_50": "rgba(0,255,255,0.5)",
    "cyan_70": "rgba(0,255,255,0.7)",
    "hot_pink": "#ff2e6d",
    "deep_navy": "#1e213f"
}

class SliderGroup(QGroupBox):
    def __init__(self, label, orientation):
        super().__init__(label)
        self.setStyleSheet(f"""
            QGroupBox {{
                border: 2px solid lightgray;
                border-radius: 10px;
                margin-top: 10px;
                background-color: black;
                color: {COLORS['cyan']};
                font-weight: bold;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 3px 3px;
            }}
        """)

        self.slider = QSlider(orientation)
        self.slider.setMinimum(-30)
        self.slider.setMaximum(30)
        self.slider.setValue(0)
        self.slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                height: 6px;
                background: {COLORS['cyan']};
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background-color: red;
                width: 14px;
                border-radius: 7px;
            }}
            QSlider::groove:vertical {{
                width: 6px;
                background: {COLORS['cyan']};
                border-radius: 3px;
            }}
            QSlider::handle:vertical {{
                background-color: red;
                height: 14px;
                border-radius: 7px;
            }}
            QSlider {{
                outline: none;              /* Remove focus outline */
                background: transparent;    /* Ensure no background effects */
                border : 0px solid white;
            }}
            QSlider:focus {{
                outline: none;              /* Remove focus outline when focused */
            }}
        """)

        self.input = QLineEdit("0")
        self.input.setFixedSize(30, 22)
        self.input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['cyan_70']};
                color: {COLORS['black']};
                border: none;
                border-radius: 5px;
                font-weight: bold;
            }}
        """)

        self.slider.valueChanged.connect(self.update_value)
        self.input.editingFinished.connect(self.update_slider)
        self.slider.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        if orientation == Qt.Orientation.Vertical:
            layout = QVBoxLayout()
            layout.setContentsMargins(8, 8, 8, 8)
            layout.setSpacing(10)

            self.slider.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
            self.slider.setMinimumHeight(0)  # Allow it to stretch fully
            self.input.setFixedSize(30, 22)

            layout.addWidget(self.input, alignment=Qt.AlignmentFlag.AlignHCenter)
            layout.addWidget(self.slider, stretch=1)

        else:   
            self.setMinimumHeight(60)
            self.setMaximumHeight(60)
            self.setMinimumWidth(250)
            self.setMaximumWidth(250)
            layout = QHBoxLayout()
            layout.setSpacing(10)
            layout.setContentsMargins(8, 8, 8, 8)
            layout.addWidget(self.input)
            layout.addWidget(self.slider)

        self.setLayout(layout)

    def update_value(self, val):
        self.input.setText(str(val))

    def update_slider(self):
        try:
            val = int(self.input.text())
            if -30 <= val <= 30:
                self.slider.setValue(val)
        except ValueError:
            pass

class TiltPanRollUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tilt Pan Roll UI")
        self.setStyleSheet(f"background-color: {COLORS['deep_navy']};")
        self.setMinimumSize(100, 100)

        main_layout = QHBoxLayout()
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # === Left Column (Tilt - Vertical) ===
        left_column = QVBoxLayout()
        left_column.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.tilt_slider = SliderGroup("Tilt", Qt.Orientation.Vertical)
        self.tilt_slider.setFixedSize(70, 200)
        self.tilt_slider.slider.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        left_column.addStretch()
        left_column.addWidget(self.tilt_slider, alignment=Qt.AlignmentFlag.AlignCenter)
        left_column.addStretch()

        # === Right Column (Pan & Roll - Horizontal) ===
        right_column = QVBoxLayout()
        right_column.setSpacing(10)
        right_column.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.pan_slider = SliderGroup("Pan", Qt.Orientation.Horizontal)
        self.pan_slider.setFixedSize(200, 70)

        self.roll_slider = SliderGroup("Roll", Qt.Orientation.Horizontal)
        self.roll_slider.setFixedSize(200, 70)

        right_column.addStretch()
        right_column.addWidget(self.pan_slider, alignment=Qt.AlignmentFlag.AlignCenter)
        right_column.addSpacing(30)
        right_column.addWidget(self.roll_slider, alignment=Qt.AlignmentFlag.AlignCenter)
        right_column.addStretch()

        # === Final Layout Assembly ===
        main_layout.addLayout(left_column)
        main_layout.addLayout(right_column, stretch=10)

        self.setLayout(main_layout)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TiltPanRollUI()
    window.show()
    sys.exit(app.exec())
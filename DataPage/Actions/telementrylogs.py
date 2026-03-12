from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSlider, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
import sys

# === Mapped from :root color palette ===
COLORS = {
    "black": "#000000",
    "white": "#ffffff",
    "cyan": "#00ffff",
    "dark_gray": "#050505",
    "cyan_20": "rgba(0,255,255,0.2)",
    "cyan_50": "rgba(0,255,255,0.5)",
    "cyan_70": "rgba(0,255,255,0.7)",
    "hot_pink": "#ff2e6d",
    "deep_navy": "rgba(0,15,30,0.95)"
}

class LogPlaybackUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Log Playback Panel")
        self.setStyleSheet(f"background-color: {COLORS['black']};")
        self.resize(700, 350)

        # Main two-column layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(30)  # Adds vertical gap between top and bottom rows

        # --- Top Row Frame ---
        top_frame = QFrame()
        top_frame.setStyleSheet("""
            QFrame {
                border: 1px solid #00ccff;
                border-radius: 6px;
                padding: 6px;
            }
        """)
        top_layout = QHBoxLayout(top_frame)
        top_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_layout.setSpacing(10)

        self.load_log_btn = self.create_button("Load Log")
        self.play_btn = self.create_button("Play")
        self.tlog_btn = self.create_button("Tlog > Kml or Graph")

        top_layout.addWidget(self.load_log_btn)
        top_layout.addWidget(self.play_btn)
        top_layout.addWidget(self.tlog_btn)

        main_layout.addWidget(top_frame)


        # --- Bottom Row Frame ---
        bottom_frame = QFrame()
        bottom_frame.setStyleSheet("""
            QFrame {
                border: 1px solid #00ccff;
                border-radius: 6px;
                padding: 6px;
            }
        """)
        bottom_layout = QVBoxLayout(bottom_frame)
        bottom_layout.setSpacing(10)

        # Speed Label
        speed_label = QLabel("Speed")
        speed_label.setStyleSheet(f"color: {COLORS['cyan']}; font-weight: bold;")
        speed_label.setFont(QFont("Arial", 9))
        bottom_layout.addWidget(speed_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Slider + % and Multiplier Labels
        slider_row = QHBoxLayout()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(100)
        self.slider.setValue(10)
        self.slider.valueChanged.connect(self.update_slider_display)
        self.slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                height: 6px;
                background: {COLORS['cyan_50']};
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background-color: {COLORS['hot_pink']};
                border: 1px solid {COLORS['white']};
                width: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }}
            QSlider::sub-page:horizontal {{
                background: {COLORS['cyan']};
                border-radius: 3px;
            }}
        """)
        slider_row.addWidget(self.slider)

        labels_col = QVBoxLayout()
        self.percent_label = QLabel("10.00 %")
        self.percent_label.setStyleSheet(f"color: {COLORS['cyan']}; font-weight: bold;")
        self.multiplier_label = QLabel("x 1.0")
        self.multiplier_label.setStyleSheet(f"color: {COLORS['cyan']}; font-weight: bold;")
        labels_col.addWidget(self.percent_label)
        labels_col.addWidget(self.multiplier_label)
        slider_row.addLayout(labels_col)

        bottom_layout.addLayout(slider_row)

        # Speed Buttons
        speed_row = QHBoxLayout()
        speed_row.setSpacing(10)
        for label in ["0.1", "0.25", "0.5", "1x", "2x", "5x", "10x"]:
            btn = self.create_button(label)
            btn.setFixedSize(40, 25)
            btn.clicked.connect(lambda _, s=label: self.set_speed(s))
            speed_row.addWidget(btn)

        bottom_layout.addLayout(speed_row)
        bottom_layout.addStretch()

        main_layout.addWidget(bottom_frame)

    def create_button(self, text):
        btn = QPushButton(text)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['black']};
                color: {COLORS['cyan']};
                border: 2px solid {COLORS['cyan']};
                border-radius: 5px;
                padding: 3px 6px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {COLORS['cyan_20']};
            }}
            QPushButton:pressed {{
                background-color: {COLORS['cyan_50']};
            }}
        """)
        return btn

    def update_slider_display(self, value):
        percent = value
        self.percent_label.setText(f"{percent:.2f} %")
        self.multiplier_label.setText(f"x {percent/10:.1f}")

    # Stub handlers for left buttons
    def load_log(self):
        print("Load Log clicked")

    def play(self):
        print("Play clicked")

    def tlog_to_kml(self):
        print("Tlog > Kml or Graph clicked")

    def set_speed(self, speed_label):
        # Remove "x" if present and convert to float
        speed_str = speed_label.replace("x", "")
        try:
            speed = float(speed_str)
            slider_value = int(speed * 10)
            self.slider.setValue(slider_value)
            print(f"Speed set to: {speed_label} (Slider: {slider_value})")
        except ValueError:
            print(f"Invalid speed label: {speed_label}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LogPlaybackUI()
    window.show()
    sys.exit(app.exec())
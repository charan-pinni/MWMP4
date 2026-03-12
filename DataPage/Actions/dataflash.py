from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout,
    QGridLayout, QGroupBox, QSizePolicy
)
from PyQt6.QtCore import Qt
import sys

class FuturisticPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mission Planner Panel")
        self.setStyleSheet("background-color: rgba(0, 15, 30, 0.95);")  # --color-deep-navy

        # Main layout aligned to top-left
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # ========== Group Box 1: Main Functions ==========
        main_group = QGroupBox("Main Functions")
        main_group.setStyleSheet("""
            QGroupBox {
                color: #00ffff;  /* --color-cyan */
                font-weight: bold;
                border: 1px solid #00ffff;
                border-radius: 8px;
                margin-top: 15px;
                background-color: rgba(0, 255, 255, 0.1);  /* --color-cyan-10 */
            }
            QGroupBox:title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 5px 5px;
            }
        """)

        main_grid = QGridLayout()
        main_grid.setSpacing(10)
        main_grid.setContentsMargins(10, 10, 10, 10)

        main_buttons = [
            ("Download DataFlash\nLog Via Mavlink", 0, 0),
            ("Review a Log", 0, 1),
            ("Auto Analysis", 0, 2),
            ("Convert .Bin\nto .Log", 1, 0),
            ("Geo Reference\nImages", 1, 1),
        ]

        main_grid.setColumnStretch(0, 1)
        main_grid.setColumnStretch(1, 1)
        main_grid.setColumnStretch(2, 1)

        for text, row, col in main_buttons:
            btn = self.create_button(text)
            main_grid.addWidget(btn, row, col)

        main_group.setLayout(main_grid)

        # ========== Group Box 2: Create Options ==========
        create_group = QGroupBox("Create Options")
        create_group.setStyleSheet("""
            QGroupBox {
                color: #00ffff;
                font-weight: bold;
                border: 1px solid #00ffff;
                border-radius: 8px;
                margin-top: 15px;
                background-color: rgba(0, 255, 255, 0.1);  /* --color-cyan-10 */
            }
            QGroupBox:title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 5px 5px;
            }
        """)

        create_grid = QGridLayout()
        create_grid.setSpacing(10)
        create_grid.setContentsMargins(10, 10, 10, 10)

        create_buttons = [
            ("Create KML + gpx", 0, 0),
            ("Create Matlab\nFile", 0, 1),
        ]

        create_grid.setColumnStretch(0, 1)
        create_grid.setColumnStretch(1, 1)

        for text, row, col in create_buttons:
            btn = self.create_button(text)
            create_grid.addWidget(btn, row, col)

        create_group.setLayout(create_grid)

        # Add both group boxes to the main layout
        main_layout.addWidget(create_group)
        main_layout.addWidget(main_group)

    def create_button(self, text):
        btn = QPushButton(text)
        btn.setMinimumHeight(60)
        btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        btn.setStyleSheet("""
            QPushButton {
                color: #00ffff;
                background-color: rgba(0, 0, 0, 0.7);
                border: 2px solid #00ffff;
                border-radius: 12px;
                font-size: 10px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #00ffff;
                color: #000000;
            }
            QPushButton:pressed {
                background-color: #00d1a0;
                border: 2px solid #00d1a0;
            }
        """)
        btn.clicked.connect(lambda _, b=text: self.handle_button_click(b))
        return btn

    def handle_button_click(self, button_text):
        """
        Placeholder for handling button clicks.
        """
        print(f"[Clicked]: {button_text}")
        pass  # You can add your logic here later

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FuturisticPanel()
    window.resize(500, 300)
    window.show()
    sys.exit(app.exec())

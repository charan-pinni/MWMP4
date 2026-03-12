from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QPushButton,
    QHBoxLayout, QGraphicsDropShadowEffect, QSizePolicy, QLineEdit,
    QCheckBox
)
from PyQt6.QtCore import Qt, QPointF, QRectF, pyqtSlot
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QBrush, QRadialGradient, QPainterPath, QLinearGradient
import sys
import math

class FuturisticCommandCenter(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Futuristic Command Terminal")
        self.resize(400, 500)
        
        self.command_history = []
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(10)
        
        # Terminal display area
        self.terminal_display = TerminalDisplay(self)
        self.terminal_display.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(self.terminal_display)
        
        # Command input area
        command_layout = QHBoxLayout()
        
        command_label = QLabel(">")
        command_label.setStyleSheet("color: #00DBFF; font-weight: bold; font-size: 14px;")
        command_layout.addWidget(command_label)
        
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("Enter command...")
        self.command_input.returnPressed.connect(self.process_command)
        self.command_input.setStyleSheet("""
            QLineEdit {
                color: #00EAFF;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 #0A1429, stop:1 #172D56);
                border: none;
                border-radius: 5px;
                padding: 8px;
                selection-background-color: #005599;
                font-family: 'Courier New';
                font-size: 12px;
            }
        """)
        command_layout.addWidget(self.command_input)
        
        # Wipe checkbox
        self.wipe_checkbox = QCheckBox("Wipe")
        self.wipe_checkbox.setStyleSheet("""
            QCheckBox {
                color: #00DBFF;
                spacing: 5px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border: 1px solid #00DBFF;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 #0066AA, stop:1 #00AAEE);
                border: 1px solid #00EAFF;
            }
        """)
        command_layout.addWidget(self.wipe_checkbox)
        
        main_layout.addLayout(command_layout)
        
        self.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0A1225, stop:1 #182440);
            border: 1px solid #0077AA;
            border-radius: 10px;
        """)
        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(10)
        shadow.setColor(QColor(0, 100, 255, 60))
        shadow.setOffset(0, 0)
        self.setGraphicsEffect(shadow)

    @pyqtSlot()
    def process_command(self):
        command = self.command_input.text()
        if not command:
            return
            
        self.command_history.append(command)
        
        # Add command processing logic here
        self.terminal_display.add_command(command)
        
        if self.wipe_checkbox.isChecked():
            self.terminal_display.wipe_display()
            self.wipe_checkbox.setChecked(False)
        
        self.command_input.clear()


class TerminalDisplay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.commands = []
        self.setMinimumSize(30, 30)
        
        glow = QGraphicsDropShadowEffect()
        glow.setBlurRadius(8)
        glow.setColor(QColor(0, 200, 255, 80))
        glow.setOffset(0, 0)
        self.setGraphicsEffect(glow)
        
        self.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 #091020, stop:1 #152235);
            border: 1px solid rgba(0, 150, 255, 0.5);
            border-radius: 5px;
        """)
    
    def add_command(self, command):
        self.commands.append(command)
        self.update()
    
    def wipe_display(self):
        self.commands.clear()
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw terminal background
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(self.rect())
        
        # Draw command history
        painter.setPen(QPen(QColor(0, 220, 255), 1))
        painter.setFont(QFont("Courier New", 10))
        
        y_position = 20
        for command in self.commands:
            painter.drawText(15, y_position, f"> {command}")
            y_position += 20
            
        # Draw blinking cursor effect
        if self.commands:
            cursor_x = 15 + painter.fontMetrics().horizontalAdvance(f"> {self.commands[-1]}")
            painter.setPen(QPen(QColor(0, 255, 255, 180), 2))
            painter.drawLine(cursor_x, y_position - 15, cursor_x, y_position - 5)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    cmd_terminal = FuturisticCommandCenter()
    cmd_terminal.show()
    sys.exit(app.exec())
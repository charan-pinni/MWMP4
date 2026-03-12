from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QGraphicsOpacityEffect 
)
from PyQt6.QtCore import Qt, QPropertyAnimation, QRect, QEasingCurve, QTimer, QPoint 
from PyQt6.QtGui import QFont, QPixmap, QPainter, QPolygon, QColor, QBrush, QPen, QLinearGradient, QFontDatabase
import sys


class CarouselButton(QPushButton):
    def __init__(self, parent=None):
        super().__init__("", parent)
        self.effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.effect)
        self.setFont(QFont("Arial", 12))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def apply_style(self, height, opacity, font_size, is_center=False):
        # Use Arial but with cyberpunk styling
        font = QFont("Arial", font_size)
        font.setWeight(QFont.Weight.Bold if is_center else QFont.Weight.Normal)
        self.setFont(font)
        self.effect.setOpacity(opacity)
        self.setVisible(True)
        self.setStyleSheet(f"""
            QPushButton {{
                color: #00DBFF;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 #0A1429, stop:1 #172D56);
                border: 1px solid #00AAFF;
                border-radius: {height // 3}px;
                text-align: center;
                padding: 2px;
                text-transform: uppercase;
            }}
        """)


class SmoothCarousel(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle("Enhanced Carousel with Controls")
        self.setFixedSize(320, 400)
        self.current_index = 0
        #print(self.current_index)

        self.labels = [
            "plane", "plane-3.3","quadplane", "skywalker", "xplane","quad", "quad-3dr", "quad-3.3", "copter", "hexa", "octa", "octa-quad", "tri", "singlecopter", "coaxcopter","rover", "boat","heli"
        ]

        self.current_index = 2
        self.base_y = 70
        self.spacing = 60
        self.height = 45

        self.is_animating = False
        self.buttons = [CarouselButton(self) for _ in range(7)]
        self.animations = []

        # 🔼 Up Button
        self.up_button = QLabel(self)
        self.up_button.setFixedSize(18,18)
        self.up_button.setPixmap(self.make_triangle_pixmap("up"))
        self.up_button.setStyleSheet("background: transparent;")
        self.up_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.up_button.mousePressEvent = lambda e: self.scroll(-1)

        # 🔽 Down Button
        self.down_button = QLabel(self)
        self.down_button.setFixedSize(18, 18)
        self.down_button.setPixmap(self.make_triangle_pixmap("down"))
        self.down_button.setStyleSheet("background: transparent;")
        self.down_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.down_button.mousePressEvent = lambda e: self.scroll(1)

        self.update_all_buttons()
        self.position_triangles()
        

    def make_triangle_pixmap(self, direction):
        pix = QPixmap(20, 20)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Create a gradient brush for cyberpunk style with updated colors
        gradient = QLinearGradient(0, 0, 20, 20)
        gradient.setColorAt(0, QColor(0, 219, 255, 220))  # #00DBFF
        gradient.setColorAt(1, QColor(0, 170, 255, 220))  # #00AAFF
        painter.setBrush(QBrush(gradient))
        
        # Add a glow effect with a pen
        painter.setPen(QPen(QColor(0, 238, 255, 150), 1))  # #00EEFF
        
        shapes = {
            "up": [QPoint(9, 2), QPoint(16, 16), QPoint(2, 16)],
            "down": [QPoint(2, 2), QPoint(16, 2), QPoint(9, 16)],
            "left": [QPoint(20, 0), QPoint(20, 20), QPoint(0, 10)],
            "right": [QPoint(0, 0), QPoint(0, 20), QPoint(20, 10)]
        }
        painter.drawPolygon(QPolygon(shapes.get(direction, [])))
        painter.end()
        return pix

    def compute_width(self, i):
        if i == 2:
            return 200  # center
        elif i in [1, 3]:
            return 150
        else:
            return 120


    def compute_font_size(self, i):
        return 13 - abs(2 - i) if 0 <= i < 5 else 11

    def compute_opacity(self, i):
        return [0.0, 0.6, 0.8, 1.0, 0.8, 0.6, 0.0][i]

    def compute_geometry(self, visual_index, width):
        x = (self.width() - width) // 2
        y = self.base_y + (visual_index - 1) * self.spacing
        return QRect(x, y, width, self.height)

    def update_all_buttons(self):
        for i in range(7):
            visual_i = i - 1
            label_index = (self.current_index + visual_i - 2) % len(self.labels)
            btn = self.buttons[i]
            width = self.compute_width(visual_i)
            font_size = self.compute_font_size(visual_i)
            opacity = self.compute_opacity(i)
            is_center = (i == 3)

            btn.setText(self.labels[label_index])
            btn.setGeometry(self.compute_geometry(i, width))
            btn.apply_style(self.height, opacity, font_size, is_center)

    def position_triangles(self):
        center_btn = self.buttons[3]

        # Right Up/Down Triangles
        ux = center_btn.geometry().right() + 8
        center_y = center_btn.geometry().top() + center_btn.height() // 2
        spacing = 3
        uy = center_y - self.up_button.height() - spacing
        dy = center_y + spacing

        self.up_button.move(ux, uy)
        self.down_button.move(ux, dy)

    def wheelEvent(self, event):
        if self.is_animating:
            return
        direction = -1 if event.angleDelta().y() > 0 else 1
        self.scroll(direction)

    def scroll(self, direction):
        if self.is_animating:
            return
        self.is_animating = True
        self.animations.clear()

        if direction == 1:
            incoming_btn = self.buttons[0]
            insert_index = 6
            visual_i = 5
            label_index = (self.current_index + 3) % len(self.labels)
        else:
            incoming_btn = self.buttons[-1]
            insert_index = 0
            visual_i = 1
            label_index = (self.current_index - 3 + len(self.labels)) % len(self.labels)

        width = self.compute_width(visual_i - 1)
        font_size = self.compute_font_size(visual_i - 1)
        start_opacity = 0.0
        is_center = visual_i == 3

        incoming_btn.setText(self.labels[label_index])
        incoming_btn.setGeometry(self.compute_geometry(insert_index, width))
        incoming_btn.apply_style(self.height, start_opacity, font_size, is_center)

        for i, btn in enumerate(self.buttons):
            new_index = i - direction
            if 0 <= new_index < 7:
                visual_i = new_index - 1
                width = self.compute_width(visual_i)
                rect = self.compute_geometry(new_index, width)
                target_opacity = self.compute_opacity(new_index)
                is_center = new_index == 3

                anim = QPropertyAnimation(btn, b"geometry", self)
                anim.setDuration(300)
                anim.setEndValue(rect)
                anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
                anim.start()
                self.animations.append(anim)

                op_anim = QPropertyAnimation(btn.effect, b"opacity", self)
                op_anim.setDuration(300)
                op_anim.setEndValue(target_opacity)
                op_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
                op_anim.start()
                self.animations.append(op_anim)

        QTimer.singleShot(300, lambda: self.recycle_buttons(direction))

    def recycle_buttons(self, direction):
        if direction == 1:
            btn = self.buttons.pop(0)
            self.buttons.append(btn)
            self.current_index = (self.current_index + 1) % len(self.labels)
        else:
            btn = self.buttons.pop()
            self.buttons.insert(0, btn)
            self.current_index = (self.current_index - 1 + len(self.labels)) % len(self.labels)

        self.update_all_buttons()
        self.position_triangles()
        self.is_animating = False


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SmoothCarousel()
    window.show()
    sys.exit(app.exec())
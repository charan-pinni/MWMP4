import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QFrame, QGraphicsDropShadowEffect, QLabel, QVBoxLayout, QHBoxLayout ,QLineEdit, QCheckBox
)
from PyQt6.QtCore import (
    QPropertyAnimation, QRect, QEasingCurve, Qt, QParallelAnimationGroup, QSequentialAnimationGroup,
    QPropertyAnimation, QPointF, QTimer, pyqtProperty, QEvent, QSize
)
from PyQt6.QtGui import QColor, QPainter, QLinearGradient, QFont, QFontDatabase, QPen, QBrush, QPixmap, QImage, QIcon
from SimulatePage.Carousel_widget import SmoothCarousel
from SimulatePage.speedy import SpeedControl
from SimulatePage.compass import CompassDisplay
import subprocess
import os
import time

class CyberBlock(QFrame):
    def __init__(self, color, index, parent=None):
        super().__init__(parent)
        self.index = index
        self.base_color = QColor(color)
        self._pulse_value = 0
        self.image = None
        self._opacity = 1.0
        
        self._glow_animation = QPropertyAnimation(self, b"pulseValue")
        self._glow_animation.setDuration(2000)
        self._glow_animation.setStartValue(0)
        self._glow_animation.setEndValue(100)
        self._glow_animation.setLoopCount(-1)
        self._glow_animation.setEasingCurve(QEasingCurve.Type.InOutSine)
        
        self.shadow = QGraphicsDropShadowEffect()
        self.shadow.setBlurRadius(20)
        self.shadow.setColor(QColor(0, 120, 255, 130))
        self.shadow.setOffset(0, 0)
        self.setGraphicsEffect(self.shadow)
        
        self.label = QLabel(str(index + 1), self)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont("Arial", 28, QFont.Weight.Bold)
        self.label.setFont(font)
        self.label.setStyleSheet("color: #CCDFFF; background-color: transparent;")
        
        self.setStyleSheet(f"""
            background-color: rgba(10, 20, 40, 180);
            border-radius: 12px;
            border: 1px solid rgba(0, 180, 255, 0.7);
        """)
        
        self.resize(100, 150)
        
        if index == 0:
            self._glow_animation.start()
            
        self.show()
    
    def set_image(self, image_path):
        try:
            self.image = QPixmap(image_path)
            self.label.setVisible(False)
            self.update()
        except Exception as e:
            print(f"Error loading image: {e}")
    
    def setPulseValue(self, value):
        self._pulse_value = value
        self.update()
        
    def pulseValue(self):
        return self._pulse_value
        
    pulseValue = pyqtProperty(float, pulseValue, setPulseValue)
    
    def setOpacity(self, opacity):
        self._opacity = opacity
        self.update()
        
    def opacity(self):
        return self._opacity
        
    opacity = pyqtProperty(float, opacity, setOpacity)
        
    def resizeEvent(self, event):
        self.label.setGeometry(0, 0, self.width(), self.height())
        super().resizeEvent(event)
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(self._opacity)
        
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor(10, 20, 40, 220))
        gradient.setColorAt(1, QColor(20, 40, 70, 220))
        painter.setBrush(gradient)
        
        if self._glow_animation.state() == QPropertyAnimation.State.Running:
            pulse_intensity = 50 + (self._pulse_value / 2)
            glow_color = QColor(0, int(180 + pulse_intensity/2), 255, 180)
        else:
            glow_color = QColor(0, 120, 200, 150)
        
        painter.setPen(QPen(glow_color, 2))
        painter.drawRoundedRect(1, 1, self.width()-2, self.height()-2, 12, 12)
        
        if self.image and not self.image.isNull():
            padding = 10
            img_rect = QRect(padding, padding, self.width() - 2*padding, self.height() - 2*padding)
            painter.drawPixmap(img_rect, self.image.scaled(img_rect.size() * 6, 
                                                         Qt.AspectRatioMode.KeepAspectRatio, 
                                                         Qt.TransformationMode.SmoothTransformation))
        else:
            painter.setPen(QPen(QColor(0, 140, 220, 40), 1))
            step = 10
            for i in range(0, self.width(), step):
                painter.drawLine(i, 0, i, self.height())
            for i in range(0, self.height(), step):
                painter.drawLine(0, i, self.width(), i)
            
        highlight_gradient = QLinearGradient(0, 0, 0, 20)
        highlight_gradient.setColorAt(0, QColor(120, 200, 255, 60))
        highlight_gradient.setColorAt(1, QColor(120, 200, 255, 0))
        painter.setBrush(highlight_gradient)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(4, 4, self.width()-8, 15, 5, 5)
    
    def set_active(self, active):
        if active:
            self._glow_animation.start()
            self.shadow.setColor(QColor(0, 180, 255, 180))
            self.shadow.setBlurRadius(25)
        else:
            self._glow_animation.stop()
            self.shadow.setColor(QColor(0, 120, 255, 130))
            self.shadow.setBlurRadius(20)
            self._pulse_value = 0
        self.update()
        
    def update_shadow(self, z_order):
        if z_order in ['center', 'left', 'right']:
            self.setVisible(True)
            self._opacity = 1.0
            
            if z_order == 'center':
                self.shadow.setBlurRadius(30)
                self.shadow.setOffset(0, 0)
                self.shadow.setColor(QColor(0, 180, 255, 180))
                self.set_active(True)
            else:
                self.shadow.setBlurRadius(20)
                self.shadow.setOffset(0, 0)
                self.shadow.setColor(QColor(0, 120, 200, 130))
                self.set_active(False)
        else:
            self.setVisible(True)
            self._opacity = 0.0
            self.set_active(False)
        self.update()


class SimulatePage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        screen = QApplication.primaryScreen()
        screen_geometry = screen.geometry()
        screen_width = screen_geometry.width()
        
        # Calculate scale factor based on screen size
        base_width = 1920  # A reference width
        self.scale_factor = (screen_width / base_width) * 2.3

        self.command_input = QLineEdit(self)
        self.command_input.setPlaceholderText("Enter command...")
        self.command_input.returnPressed.connect(self.process_command)
        
        self.wipe_checkbox = QCheckBox("Wipe", self)
        self.command_label = QLabel(">", self)

        self.sim_button = QPushButton("BEGIN SIMULATION", self)
        self.sim_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sim_button.clicked.connect(self.begin_simulation)
        
        # Apply the stylesheet
        self.sim_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 0, 0, 0.9);
                color: rgba(0, 180, 255, 255);
                width: 120px;
                border: 1px solid rgba(0, 180, 255, 255);
                border-radius: 12px;
                padding: 8px 18px;
                font-family: 'outfit', sans-serif;
                font-size: 12px;
                font-weight: bold;
                text-transform: uppercase;
                letter-spacing: 1px;
            }
            
            QPushButton:hover {
                background-color: rgba(0, 30, 30, 0.9);
            }
            
            QPushButton:pressed {
                background-color: rgba(0, 40, 40, 0.9);
            }
        """)
    
        # Add glow effect
        sim_button_glow = QGraphicsDropShadowEffect()
        sim_button_glow.setBlurRadius(15)
        sim_button_glow.setColor(QColor(0, 255, 255, 80))
        sim_button_glow.setOffset(0, 0)
        self.sim_button.setGraphicsEffect(sim_button_glow)
        
        center_position = QRect(345, 15, 150, 220)
        
        small_width = int(center_position.width() * 0.3)
        small_height = int(center_position.height() * 0.3)
        
        # Adjust position values to ensure left side card is visible
        base_positions = {
            'left': QRect(170, 35, 110, 165),
            'center': QRect(345, 15, 150, 220),
            'right': QRect(520, 35, 110, 165),
        }
        
        self.positions = {}
        for key, rect in base_positions.items():
            new_x = rect.x() * self.scale_factor
            new_y = rect.y() * self.scale_factor
            new_width = rect.width() * self.scale_factor
            new_height = rect.height() * self.scale_factor
            self.positions[key] = QRect(int(new_x), int(new_y), int(new_width), int(new_height))

        self.z_orders = {
            'left': 30,
            'center': 40,
            'right': 30,
        }

        self.vertical_carousel = SmoothCarousel(self)

        self.speed_control = SpeedControl(self)

        self.speed_control.setStyleSheet("""
            background-color: rgba(10, 20, 40, 180);
            border-radius: 12px;
            border: 1px solid rgba(0, 180, 255, 0.7);
        """)

        # Create the compass display and style it
        self.compass_display = CompassDisplay(self)
        self.compass_display.setMinimumSize(30, 30)
        
        # Add shadow effect to compass
        compass_glow = QGraphicsDropShadowEffect()
        compass_glow.setBlurRadius(3)
        compass_glow.setColor(QColor(0, 180, 255, 150))
        compass_glow.setOffset(0, 0)
        self.compass_display.setGraphicsEffect(compass_glow)

        self.colors = [ "#0066CC", "#00AAFF", "#0088EE"]
        self.blocks = [CyberBlock(color, i, self) for i, color in enumerate(self.colors)]
        
        self.blocks[0].set_image("assets/firmwares/plane4.png")
        self.blocks[1].set_image("assets/firmwares/copter4.png")
        self.blocks[2].set_image("assets/firmwares/heli4.png")
        
        self.index = 0
        self.is_animating = False
        self.sim_started = False
        self.setup_buttons()
        self.style_command_elements()
        self.speed_control.slider.valueChanged.connect(self.on_speed_changed)
        self.update_positions(initial=True)
        self.compass_display.set_direction(0)

    def update_compass_direction(self):
        direction = (self.speed_control.slider.value() / 100.0) * 359.0
        self.compass_display.set_direction(direction)
    
    
    def begin_simulation(self):
        pass

    def on_speed_changed(self):
        speed = self.get_current_speed()
        print(f"Speed changed to: {speed}x")

    def style_command_elements(self):
        self.command_input.setStyleSheet("""
            QLineEdit {
                color: #00EAFF;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                            stop:0 #172D56, stop:1 #172D56);
                border: none;
                border-radius: 5px;
                padding: 8px;
                selection-background-color: #005599;
                font-family: 'Courier New';
                font-size: 12px;
            }
        """)
        
        self.command_label.setStyleSheet("color: #00DBFF; font-weight: bold; font-size: 14px;")
        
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

    def get_current_speed(self):
        return self.speed_control.slider.value() / 10.0

    def process_command(self):
        command = self.command_input.text()
        if not command:
            return
            
        print(f"Command entered: {command}")
        
        if self.wipe_checkbox.isChecked():
            # Add your wipe functionality here
            self.wipe_checkbox.setChecked(False)
        
        self.command_input.clear()
            
    def setup_buttons(self):
        self.button_container = QWidget(self)
        
        self.button_layout = QHBoxLayout(self.button_container)
        
        self.left_btn = QPushButton()
        self.right_btn = QPushButton()
        
        self.left_btn.setFlat(True)
        self.right_btn.setFlat(True)
        
        button_size = int(50 * self.scale_factor)
        
        try:
            left_icon = QPixmap("assets/firmwares/left_arrow.png")
            right_icon = QPixmap("assets/firmwares/right_arrow.png")
            
            self.left_btn.setIcon(QIcon(left_icon))
            self.right_btn.setIcon(QIcon(right_icon))
            
            self.left_btn.setIconSize(QSize(button_size, button_size))
            self.right_btn.setIconSize(QSize(button_size, button_size))
        except Exception as e:
            print(f"Error loading button images: {e}")
            self.left_btn.setText("←")
            self.right_btn.setText("→")
        
        self.left_btn.setFixedSize(button_size, button_size)
        self.right_btn.setFixedSize(button_size, button_size)
        
        btn_style = """
            QPushButton {
                background-color: transparent;
                border: none;
            }
            QPushButton:hover {
                background-color: transparent;
            }
            QPushButton:pressed {
                background-color: transparent;
            }
        """
        
        self.left_btn.setStyleSheet(btn_style)
        self.right_btn.setStyleSheet(btn_style)
        
        self.left_glow = QGraphicsDropShadowEffect()
        self.left_glow.setBlurRadius(10)
        self.left_glow.setColor(QColor(0, 150, 255, 80))
        self.left_glow.setOffset(0, 0)
        
        self.right_glow = QGraphicsDropShadowEffect()
        self.right_glow.setBlurRadius(10)
        self.right_glow.setColor(QColor(0, 150, 255, 80))
        self.right_glow.setOffset(0, 0)
        
        self.left_btn.setGraphicsEffect(self.left_glow)
        self.right_btn.setGraphicsEffect(self.right_glow)
        
        self.button_layout.addStretch(1)
        self.button_layout.addWidget(self.left_btn)
        self.button_layout.addSpacing(int(30 * self.scale_factor))
        self.button_layout.addWidget(self.right_btn)
        self.button_layout.addStretch(1)
        
        self.left_btn.clicked.connect(lambda: self.slide("right"))
        self.right_btn.clicked.connect(lambda: self.slide("left"))
        
        self.left_btn.installEventFilter(self)
        self.right_btn.installEventFilter(self)

    def eventFilter(self, watched, event):
        if watched in [self.left_btn, self.right_btn]:
            if event.type() == QEvent.Type.Enter:
                glow = watched.graphicsEffect()
                glow.setBlurRadius(25)
                glow.setColor(QColor(0, 220, 255, 200))
                return False
                
            elif event.type() == QEvent.Type.Leave:
                glow = watched.graphicsEffect()
                glow.setBlurRadius(10)
                glow.setColor(QColor(0, 150, 255, 80))
                return False
                
            elif event.type() == QEvent.Type.MouseButtonPress:
                glow = watched.graphicsEffect()
                glow.setBlurRadius(30)
                glow.setColor(QColor(0, 255, 255, 255))
                return False
                
            elif event.type() == QEvent.Type.MouseButtonRelease:
                glow = watched.graphicsEffect()
                glow.setBlurRadius(25)
                glow.setColor(QColor(0, 220, 255, 200))
                return False
                
        return super().eventFilter(watched, event)
        
    def get_indices(self):
        total = len(self.blocks)  # Now 3
        center = self.index % total
        left = (center - 1) % total
        right = (center + 1) % total

        return {
            'left': left,
            'center': center,
            'right': right
        }

        
    def update_positions(self, initial=False):
        indices = self.get_indices()
        
        blocks_by_position = {pos: self.blocks[idx] for pos, idx in indices.items()}

        # Raise center on top, then left/right
        for pos in ['left', 'right', 'center']:
            blocks_by_position[pos].raise_()

        self.speed_control.raise_()
        self.button_container.raise_()
        self.compass_display.raise_()

        self.command_label.raise_()
        self.command_input.raise_()
        self.wipe_checkbox.raise_()
        self.sim_button.raise_() 

        for position, block in blocks_by_position.items():
            block.update_shadow(position)
            if initial:
                block.setGeometry(self.positions[position])
            else:
                self.animate_block(block, self.positions[position], position)

    
    def animate_block(self, block, target_rect, position):
        anim_group = QParallelAnimationGroup()
        
        geom_anim = QPropertyAnimation(block, b"geometry")
        geom_anim.setDuration(500)
        geom_anim.setEasingCurve(QEasingCurve.Type.OutQuint)
        geom_anim.setStartValue(block.geometry())
        geom_anim.setEndValue(target_rect)
        anim_group.addAnimation(geom_anim)
        
        if position in ['off_left', 'off_right']:
            opacity_anim = QPropertyAnimation(block, b"opacity")
            opacity_anim.setDuration(500)
            opacity_anim.setEasingCurve(QEasingCurve.Type.OutQuint)
            opacity_anim.setStartValue(block._opacity)
            opacity_anim.setEndValue(0.3)  # Make off-positions visible but faded
            anim_group.addAnimation(opacity_anim)
        elif position in ['left', 'right', 'center']:
            opacity_anim = QPropertyAnimation(block, b"opacity")
            opacity_anim.setDuration(500)
            opacity_anim.setEasingCurve(QEasingCurve.Type.OutQuint)
            opacity_anim.setStartValue(block._opacity)
            opacity_anim.setEndValue(1.0)
            anim_group.addAnimation(opacity_anim)
        
        anim_group.start()
        block.animation_group = anim_group
    
    def slide(self, direction):
        if self.is_animating:
            return
            
        self.is_animating = True
        
        if direction == "left":
            self.index = (self.index + 1) % len(self.blocks)
        elif direction == "right":
            self.index = (self.index - 1) % len(self.blocks)
            
        self.update_positions()
        
        QTimer.singleShot(550, self.reset_animation_lock)
    
    def reset_animation_lock(self):
        self.is_animating = False
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Left:
            self.slide("right")
        elif event.key() == Qt.Key.Key_Right:
            self.slide("left")
        super().keyPressEvent(event)
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor(5, 10, 20, 200))
        gradient.setColorAt(0.5, QColor(10, 25, 45, 200))
        gradient.setColorAt(1, QColor(5, 15, 30, 200))
        painter.setBrush(gradient)
        
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(0, 0, self.width(), self.height())
        
        painter.setPen(QPen(QColor(0, 150, 255, 15), 1))
        grid_spacing = 20
        
        for y in range(0, self.height(), grid_spacing):
            painter.drawLine(0, y, self.width(), y)
            
        for x in range(0, self.width(), grid_spacing):
            painter.drawLine(x, 0, x, self.height())
        
    def resizeEvent(self, event):
        parent_width = self.width()
        parent_height = self.height()
        
        center_x = parent_width / 2 

        command_width = int(250 * self.scale_factor) + 300
        command_height = int(int(40 * self.scale_factor) * .5)

        button_y = self.button_container.y() + self.button_container.height()
        command_y = button_y + 20
        
        label_width = int(20 * self.scale_factor)

        self.command_label.setGeometry(
            int(center_x - command_width/2 + 20),
            command_y + 110,
            label_width*0,
            command_height*0
        )
        
        # Position command input
        self.command_input.setGeometry(
            int(center_x - command_width/2 + label_width + 20),
            command_y + 110,
            int(command_width - label_width - 70 * self.scale_factor),
            command_height
        )
        
        # Position wipe checkbox
        self.wipe_checkbox.setGeometry(
            int(center_x + command_width/2 - 60 * self.scale_factor +20),
            command_y + 110,
            int(60 * self.scale_factor),
            command_height
        )

        sim_button_width = 200
        sim_button_height = command_height
        sim_button_x = self.wipe_checkbox.x() + self.wipe_checkbox.width() + 0
        sim_button_y = command_y + 110
        
        self.sim_button.setGeometry(
            sim_button_x,
            sim_button_y,
            sim_button_width,
            sim_button_height
        )
        
        carousel_height = int(220 * self.scale_factor)
        carousel_center_y = (parent_height - carousel_height) / 2 - 80
        
        center_pos = QRect(
            int(center_x - 75 * self.scale_factor), 
            int(carousel_center_y),
            int(150 * self.scale_factor), 
            int(220 * self.scale_factor)
        )
        
        small_width = int(center_pos.width() * 0.3)
        small_height = int(center_pos.height() * 0.3)
        
        # Adjust positions for better visibility of all cards
        self.positions = {
            'off_left': QRect(
                int(center_x - 200 * self.scale_factor), 
                int(carousel_center_y + 60 * self.scale_factor),
                int(small_width * 1.2), int(small_height * 1.2)
            ),
            'left': QRect(
                int(center_x - 175 * self.scale_factor), 
                int(carousel_center_y + 25 * self.scale_factor), 
                int(110 * self.scale_factor), 
                int(165 * self.scale_factor)
            ),
            'center': center_pos,
            'right': QRect(
                int(center_x + 65 * self.scale_factor), 
                int(carousel_center_y + 25 * self.scale_factor), 
                int(110 * self.scale_factor), 
                int(165 * self.scale_factor)
            ),
            'off_right': QRect(
                int(center_x + 120 * self.scale_factor), 
                int(carousel_center_y + 60 * self.scale_factor),
                int(small_width * 1.2), int(small_height * 1.2)
            )
        }

        button_container_width = int(180 * self.scale_factor)
        button_container_height = int(70 * self.scale_factor)
        button_y = carousel_center_y + carousel_height + 20
        
        self.button_container.setGeometry(
            int(center_x - button_container_width/2),
            int(button_y),
            button_container_width,
            button_container_height
        )
        
        # Position compass display below the center, beneath the button container
        compass_width = int(75 * self.scale_factor)
        compass_height = int(130 * self.scale_factor)
        compass_x = center_x - compass_width/2 - 440
        compass_y = button_y + button_container_height - 100
        
        self.compass_display.setGeometry(
            int(compass_x),
            int(compass_y),
            compass_width,
            compass_height 
        )
        
        vertical_carousel_width = int(100 * self.scale_factor)
        vertical_carousel_height = int(300 * self.scale_factor)
        
        vertical_x = int(center_x - 400 * self.scale_factor)
        vertical_y = int(carousel_center_y - 20 * self.scale_factor)
        
        self.vertical_carousel.setGeometry(
            vertical_x,
            vertical_y,
            vertical_carousel_width,
            vertical_carousel_height
        )
        
        speed_control_width = int(100 * self.scale_factor)
        speed_control_height = int(300 * self.scale_factor)
        
        speed_control_x = int(center_x + 235 * self.scale_factor)
        speed_control_y = int(carousel_center_y - 30 * self.scale_factor)
        
        self.speed_control.setGeometry(
            speed_control_x,
            speed_control_y,
            speed_control_width,
            speed_control_height
        )

        self.update_positions(initial=True)
        
        super().resizeEvent(event)
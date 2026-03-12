from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QFrame, QStackedWidget,
    QLabel, QHBoxLayout, QGraphicsDropShadowEffect, QToolTip
)
from PyQt6.QtGui import QPainter, QRegion, QBitmap, QPixmap, QIcon, QColor, QFont, QPen, QBrush, QPalette
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QSize, QPoint, pyqtProperty, QParallelAnimationGroup, QFile
from PyQt6.QtSvg import QSvgRenderer
import sys
from DataPage.data import DataPage
from PlanPage.plan import PlanPage
from SimulatePage.simulate import SimulatePage

def getBetterScaledPixmap(path, target_width, target_height=None):
    """Load and scale a pixmap with improved HiDPI awareness"""
    if target_height is None:
        target_height = target_width
        
    # Try to load a version at 2x or 3x resolution first
    for scale in [3, 2, 1]:
        base_name = path.rsplit('.', 1)[0]
        ext = path.rsplit('.', 1)[1] if '.' in path else ''
        hi_res_path = f"{base_name}@{scale}x.{ext}" if ext else f"{base_name}@{scale}x"
        
        if QFile.exists(hi_res_path):
            pixmap = QPixmap(hi_res_path)
            if not pixmap.isNull():
                return pixmap.scaled(
                    target_width * scale, 
                    target_height * scale,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
    
    # Fall back to regular file
    pixmap = QPixmap(path)
    if not pixmap.isNull():
        # Scale to target size with high quality
        return pixmap.scaled(
            target_width, 
            target_height,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
    
    # Return empty pixmap if loading failed
    empty_pixmap = QPixmap(target_width, target_height)
    empty_pixmap.fill(Qt.GlobalColor.transparent)
    return empty_pixmap


class GlowingIcon(QFrame):
    def __init__(self, icon_path, tooltip_text, parent=None):
        super().__init__(parent)
        # Get screen DPI for better scaling
        self.screen = QApplication.primaryScreen()
        self.pixel_ratio = self.screen.devicePixelRatio()
        
        self.setFixedSize(42, 42)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tooltip_text = tooltip_text
        self.is_active = False
        self.hover = False
        self._pulse_value = 0
        self._scale = 0.9  # Start at 90% size when not selected
        self._pop_scale = 1.0  # For the pop animation
        self.tooltip_timer = QTimer(self)
        self.tooltip_timer.setSingleShot(True)
        self.tooltip_timer.timeout.connect(self.showToolTip)

        # Set tooltip - will be shown with delay now instead of immediately
        self.setToolTip(tooltip_text)

        self.icon = getBetterScaledPixmap(icon_path, 42)
        self.is_svg = False
        
        # Set up the glow animation
        self._glow_animation = QPropertyAnimation(self, b"pulseValue")
        self._glow_animation.setDuration(2000)
        self._glow_animation.setStartValue(0)
        self._glow_animation.setEndValue(100)
        self._glow_animation.setLoopCount(-1)
        self._glow_animation.setEasingCurve(QEasingCurve.Type.InOutSine)
        
        # Set up the pop animation
        self._pop_animation = QPropertyAnimation(self, b"popScale")
        self._pop_animation.setDuration(300)
        self._pop_animation.setEasingCurve(QEasingCurve.Type.OutBack)
        
        # Add drop shadow effect
        self.shadow = QGraphicsDropShadowEffect()
        self.shadow.setBlurRadius(15)
        self.shadow.setColor(QColor(0, 180, 255, 150))
        self.shadow.setOffset(0, 0)
        self.setGraphicsEffect(self.shadow)
        
        # Initialize style
        self.setStyleSheet("""
            background-color: transparent;
        """)
        
    def setPulseValue(self, value):
        self._pulse_value = value
        self.update()
        
    def pulseValue(self):
        return self._pulse_value
        
    pulseValue = pyqtProperty(float, pulseValue, setPulseValue)
    
    def setPopScale(self, value):
        self._pop_scale = value
        self.update()
        
    def popScale(self):
        return self._pop_scale
        
    popScale = pyqtProperty(float, popScale, setPopScale)
    
    def setActive(self, active):
        self.is_active = active
        if active:
            # Pop animation
            self._pop_animation.setStartValue(1.0)
            self._pop_animation.setEndValue(1.25)  # Pop to 125% size for more dramatic effect
            self._pop_animation.start()
            QTimer.singleShot(150, self._startShrinkAnimation)
            
            # Start glow animation
            self._glow_animation.start()
            self.shadow.setColor(QColor(0, 255, 255, 200))
            self.shadow.setBlurRadius(20)
            self._scale = 1.0  # Full size when selected
        else:
            self._glow_animation.stop()
            self.shadow.setColor(QColor(0, 180, 255, 100))
            self.shadow.setBlurRadius(15)
            self._scale = 0.9  # 90% size when not selected
            self._pop_scale = 1.0  # Reset pop scale
        self.update()
    
    def _startShrinkAnimation(self):
        # Shrink back to normal size with a slight bounce
        self._pop_animation.setStartValue(1.25)
        self._pop_animation.setEndValue(1.0)
        self._pop_animation.start()
    
    def showToolTip(self):
        # Show tooltip with current global position
        QToolTip.showText(self.mapToGlobal(QPoint(self.width() + 10, self.height() // 2)), self.tooltip_text)
        
    def enterEvent(self, event):
        self.hover = True
        self.shadow.setColor(QColor(100, 200, 255, 180))
        
        # Start tooltip timer (will show after delay)
        self.tooltip_timer.start(1000)  # 1 second delay
        
        self.update()
        
    def leaveEvent(self, event):
        self.hover = False
        if not self.is_active:
            self.shadow.setColor(QColor(0, 180, 255, 100))
        else:
            self.shadow.setColor(QColor(0, 255, 255, 200))
        
        # Cancel tooltip timer if it's still running
        if self.tooltip_timer.isActive():
            self.tooltip_timer.stop()
            
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        # Center point for the square
        center_x = self.width() / 2
        center_y = self.height() / 2
        
        # Calculate the scaled size and position
        combined_scale = self._scale * self._pop_scale
        size = min(self.width(), self.height()) * combined_scale
        x = center_x - (size / 2)
        y = center_y - (size / 2)
        
        # Reduced corner radius by half (previously up to 40% of size, now 20%)
        corner_radius = 12  # Reduced from 15 to 7.5
        
        if self.is_active:
            # Calculate pulse intensity
            pulse_intensity = 50 + (self._pulse_value / 2)
            cyan_color = QColor(0, int(200 + (pulse_intensity / 5)), 255, 180)
            
            # Draw glowing background
            bg_gradient = QColor(20, 60, 120, 150)
            if self.hover:
                bg_gradient = QColor(30, 80, 150, 180)
            
            painter.setBrush(QBrush(bg_gradient))
            painter.setPen(QPen(cyan_color, 2))
            painter.drawRoundedRect(int(x), int(y), int(size), int(size), corner_radius, corner_radius)
            
            # Removed ripple effect code
        else:
            # Non-active state
            bg_color = QColor(20, 40, 80, 120)
            if self.hover:
                bg_color = QColor(40, 80, 120, 150)
            
            painter.setBrush(QBrush(bg_color))
            painter.setPen(QPen(QColor(60, 120, 180, 150), 1.5))
            painter.drawRoundedRect(int(x), int(y), int(size), int(size), corner_radius, corner_radius)
        
        # Draw icon with high quality rendering
        if not self.icon.isNull():
            # Scale the icon based on our current combined scale
            icon_size = int(24 * combined_scale)  # Smaller icon within the button
            
            # Create scaled version of the icon with proper HiDPI awareness
            icon_x = int(center_x - (icon_size / 2))
            icon_y = int(center_y - (icon_size / 2))
            
            if hasattr(self.icon, 'devicePixelRatioF'):
                # Account for HiDPI when positioning
                actual_size = icon_size * self.icon.devicePixelRatioF()
                display_size = QSize(icon_size, icon_size)
                painter.drawPixmap(icon_x, icon_y, icon_size, icon_size, self.icon)
            else:
                # For older Qt versions that don't have devicePixelRatioF
                scaled_icon = self.icon.scaled(
                    icon_size, icon_size, 
                    Qt.AspectRatioMode.KeepAspectRatio, 
                    Qt.TransformationMode.SmoothTransformation
                )
                painter.drawPixmap(icon_x, icon_y, scaled_icon)

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        # Set up HiDPI tracking
        self.screen = QApplication.primaryScreen()
        self.pixel_ratio = self.screen.devicePixelRatio()
        
        self.setWindowTitle("NextGen Flight Simulator")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.showMaximized()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Main layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Content container - removed border radius
        content_container = QWidget()
        content_container.setObjectName("contentContainer")
        content_container.setStyleSheet("""
            #contentContainer {
                background-color: #121218;
            }
        """)
        
        container_layout = QHBoxLayout()
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)
        
        # Create sidebar frame - reduced width from 90 to 70
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(70)  # Reduced from 90 to 70
        self.sidebar.setStyleSheet("""
            #sidebar {
                background: qlineargradient(
                    x1: 0, y1: 0,
                    x2: 1, y2: 1,
                    stop: 0 #040c20,
                    stop: 0.4 #061638,
                    stop: 1 #082050
                );
                border-right: 1px solid #0a3060;
            }
        """)
        
        # Add glow effect to sidebar
        sidebar_shadow = QGraphicsDropShadowEffect()
        sidebar_shadow.setBlurRadius(20)
        sidebar_shadow.setColor(QColor(0, 100, 200, 70))
        sidebar_shadow.setOffset(0, 0)
        self.sidebar.setGraphicsEffect(sidebar_shadow)
        
        # Sidebar layout - reduced left/right margins
        sidebar_layout = QVBoxLayout()
        sidebar_layout.setContentsMargins(2, 20, 2, 20)  # Reduced horizontal margins
        sidebar_layout.setSpacing(0)
        sidebar_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        
        # Logo at the top with enhanced glow effect
        logo_container = QFrame()
        logo_container.setFixedHeight(70)
        logo_layout = QVBoxLayout()
        logo_layout.setContentsMargins(5, 5, 5, 5)
        logo_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        logo_label = QLabel()
        
        # Improved logo loading with our helper functions
        logo_pixmap = getBetterScaledPixmap("assets/icons/logo.png", 50)
            
        logo_label.setPixmap(logo_pixmap)
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Add glow effect to logo
        logo_shadow = QGraphicsDropShadowEffect()
        logo_shadow.setBlurRadius(30)
        logo_shadow.setColor(QColor(225, 0, 0, 225))
        logo_shadow.setOffset(0, 0)
        logo_label.setGraphicsEffect(logo_shadow)
        
        logo_layout.addWidget(logo_label)
        logo_container.setLayout(logo_layout)
        
        # Add separator line
        separator1 = QFrame()
        separator1.setFrameShape(QFrame.Shape.HLine)
        separator1.setFixedHeight(1)
        separator1.setStyleSheet("background-color: #0a3060;")
        
        # Middle navigation section - increased spacing after logo by 50%
        nav_container = QFrame()
        nav_layout = QVBoxLayout()
        nav_layout.setContentsMargins(2, 30, 2, 20)  # Adjusted horizontal margins
        nav_layout.setSpacing(40)  # Increased spacing between icons from 25 to 40
        nav_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        
        self.data_btn = GlowingIcon("assets/icons/data-icon.png", "DATA")    
        self.plan_btn = GlowingIcon("assets/icons/plan-icon.png", "PLAN")
        self.simulate_btn = GlowingIcon("assets/icons/simulate-icon.png", "SIM")
        
        # Connect buttons to page switching
        self.data_btn.mousePressEvent = lambda e: self.change_page(0)
        self.plan_btn.mousePressEvent = lambda e: self.change_page(1)
        self.simulate_btn.mousePressEvent = lambda e: self.change_page(2)
        
        # Add buttons to navigation layout
        nav_layout.addWidget(self.data_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        nav_layout.addWidget(self.plan_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        nav_layout.addWidget(self.simulate_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        nav_container.setLayout(nav_layout)
        
        # Add another separator
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.Shape.HLine)
        separator2.setFixedHeight(1)
        separator2.setStyleSheet("background-color: #0a3060;")
        
        # Power button at bottom with improved quality
        close_container = QFrame()
        close_layout = QVBoxLayout()
        close_layout.setContentsMargins(5, 5, 5, 5)
        close_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.close_btn = QPushButton()

        power_pixmap = getBetterScaledPixmap("assets/icons/power-icon.png", 18)
        power_icon = QIcon(power_pixmap)
            
        self.close_btn.setIcon(power_icon)
        self.close_btn.setIconSize(QSize(18, 18))  # Reduced from 20 to match smaller sidebar
        self.close_btn.setFixedSize(36, 36)  # Reduced from 40 to match smaller sidebar
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: #0a1530;
                border: 1px solid #0a3060;
                border-radius: 9px;  /* Reduced to match smaller button */
                color: #cccccc;
            }QPushButton:hover {
                background-color: #8B0000;
                border: 1px solid #FF0000;
            }""")
        
        # Add shadow to power button
        close_shadow = QGraphicsDropShadowEffect()
        close_shadow.setBlurRadius(10)
        close_shadow.setColor(QColor(255, 0, 0, 100))
        close_shadow.setOffset(0, 0)
        self.close_btn.setGraphicsEffect(close_shadow)
        
        self.close_btn.clicked.connect(self.close)
        close_layout.addWidget(self.close_btn)
        close_container.setLayout(close_layout)
        
        # Add widgets to sidebar layout
        sidebar_layout.addWidget(logo_container)
        sidebar_layout.addWidget(separator1)
        sidebar_layout.addWidget(nav_container)
        sidebar_layout.addStretch()
        sidebar_layout.addWidget(separator2)
        sidebar_layout.addWidget(close_container)
        
        self.sidebar.setLayout(sidebar_layout)
        
        # Page stack for content
        self.stack = QStackedWidget()
        self.stack.addWidget(DataPage())
        self.stack.addWidget(PlanPage())
        self.stack.addWidget(SimulatePage())
        
        # Add sidebar and content to container
        container_layout.addWidget(self.sidebar)
        container_layout.addWidget(self.stack)
        content_container.setLayout(container_layout)
        
        # Add content container to main layout
        main_layout.addWidget(content_container)
        self.setLayout(main_layout)
        
        # Set initial active page
        self.change_page(0)
        
        # Start entrance animations when window is shown
        QTimer.singleShot(100, self.start_entrance_animations)
    
    def start_entrance_animations(self):
        # Create animation group
        self.anim_group = QParallelAnimationGroup()
        
        # Animate each button entrance
        for i, btn in enumerate([self.data_btn, self.plan_btn, self.simulate_btn]):
            pos_anim = QPropertyAnimation(btn, b"pos")
            pos_anim.setDuration(800 + (i * 100))
            pos_anim.setStartValue(QPoint(-100, btn.pos().y()))
            pos_anim.setEndValue(btn.pos())
            pos_anim.setEasingCurve(QEasingCurve.Type.OutBack)
            self.anim_group.addAnimation(pos_anim)
        
        # Start all animations
        self.anim_group.start()
    
    def change_page(self, index):
        # Update active state for buttons
        self.data_btn.setActive(index == 0)
        self.plan_btn.setActive(index == 1)
        self.simulate_btn.setActive(index == 2)
        
        # Change page in stack
        self.stack.setCurrentIndex(index)
    
    def paintEvent(self, event):
        # Create straight corners for the main window
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(18, 18, 24))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(self.rect())

    def resizeEvent(self, event):
        super().resizeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Enable HiDPI support - compatible approach
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    elif hasattr(Qt.ApplicationAttribute, 'AA_UseHighDpiPixmaps'):
        app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    elif hasattr(Qt.ApplicationAttribute, 'AA_EnableHighDpiScaling'):
        app.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    
    # Set application style
    app.setStyle("Fusion")
    
    # Create dark palette
    dark_palette = app.palette()
    dark_palette.setColor(QPalette.ColorRole.Window, QColor(18, 18, 24))
    dark_palette.setColor(QPalette.ColorRole.WindowText, QColor(200, 220, 255))
    dark_palette.setColor(QPalette.ColorRole.Base, QColor(15, 15, 20))
    dark_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(20, 20, 30))
    dark_palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(0, 0, 10))
    dark_palette.setColor(QPalette.ColorRole.ToolTipText, QColor(100, 180, 255))
    dark_palette.setColor(QPalette.ColorRole.Text, QColor(200, 220, 255))
    dark_palette.setColor(QPalette.ColorRole.Button, QColor(20, 30, 50))
    dark_palette.setColor(QPalette.ColorRole.ButtonText, QColor(200, 220, 255))
    dark_palette.setColor(QPalette.ColorRole.Link, QColor(0, 180, 255))
    dark_palette.setColor(QPalette.ColorRole.Highlight, QColor(0, 120, 215))
    dark_palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    
    # Apply dark palette
    app.setPalette(dark_palette)
    
    # Set global tooltip style with more padding and smaller font
    app.setStyleSheet("""
        QToolTip {
            background-color: #041525;
            color: #7EB6FF;
            border: 1px solid #0a3060;
            border-radius: 4px;
            padding: 2px 2px;  /* Increased padding */
            font-size: 9px;    /* Reduced font size */
        }
    """)
    
    # Create and show window
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
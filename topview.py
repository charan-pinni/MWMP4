from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPixmap, QPainter, QPaintEvent
import sys
import os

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

class BackgroundImageWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Background Image Widget")
        self.resize(700, 350)
        
        # Load background image
        self.background_image = None
        self.load_background_image()
        
        # Setup layout and text elements
        self.setup_ui()
    
    def load_background_image(self):
        
        self.background_image = QPixmap("allview.png" )
    
    def setup_ui(self):
        """Setup the UI layout with text overlays"""
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # Title text at the top
        title_label = QLabel("System Overview")
        title_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['white']};
                background-color: rgba(0, 0, 0, 120);
                border: 2px solid {COLORS['cyan']};
                border-radius: 8px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 18px;
            }}
        """)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        
        # Center content area
        center_layout = QHBoxLayout()
        center_layout.addStretch()
        
        # Info panel
        info_panel = QLabel("Status: Active\nMode: Monitoring\nConnections: 3")
        info_panel.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['cyan']};
                background-color: rgba(0, 0, 0, 150);
                border: 1px solid {COLORS['cyan']};
                border-radius: 6px;
                padding: 15px;
                font-size: 12px;
            }}
        """)
        info_panel.setFont(QFont("Arial", 12))
        info_panel.setFixedSize(150, 100)
        
        center_layout.addWidget(info_panel)
        center_layout.addStretch()
        
        # Bottom status bar
        status_label = QLabel("Ready - All Systems Operational")
        status_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['white']};
                background-color: rgba(0, 0, 0, 120);
                border: 1px solid {COLORS['hot_pink']};
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
            }}
        """)
        status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        
        # Add widgets to main layout
        main_layout.addWidget(title_label)
        main_layout.addStretch()
        main_layout.addLayout(center_layout)
        main_layout.addStretch()
        main_layout.addWidget(status_label)
    
    def paintEvent(self, event: QPaintEvent):
        """Override paint event to draw background image"""
        painter = QPainter(self)
        
        if self.background_image:
            # Scale image to fit widget while maintaining aspect ratio
            scaled_pixmap = self.background_image.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            
            # Center the image
            x = (self.width() - scaled_pixmap.width()) // 2
            y = (self.height() - scaled_pixmap.height()) // 2
            
            painter.drawPixmap(x, y, scaled_pixmap)
        
        # Call parent paint event to draw child widgets
        super().paintEvent(event)

# Alternative implementation using QLabel with background image
class BackgroundImageWidgetAlternative(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Background Image Widget (Alternative)")
        self.resize(700, 350)
        self.setup_ui_alternative()
    
    def setup_ui_alternative(self):
        """Alternative approach using QLabel with stylesheet background"""
        # Get parent directory path
        current_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(current_dir)
        image_path = os.path.join(parent_dir, "allview.png")
        
        # Convert path for stylesheet (use forward slashes)
        image_path = image_path.replace("\\", "/")
        
        # Create background label
        background_label = QLabel(self)
        background_label.setGeometry(0, 0, 700, 350)
        
        # Set background image via stylesheet
        if os.path.exists(image_path.replace("/", os.sep)):
            background_label.setStyleSheet(f"""
                QLabel {{
                    background-image: url({image_path});
                    background-repeat: no-repeat;
                    background-position: center;
                    background-size: cover;
                }}
            """)
        else:
            background_label.setStyleSheet(f"""
                QLabel {{
                    background-color: {COLORS['dark_gray']};
                }}
            """)
        
        # Overlay layout
        overlay_layout = QVBoxLayout(self)
        overlay_layout.setContentsMargins(20, 20, 20, 20)
        overlay_layout.setSpacing(20)
        
        # Title
        title = QLabel("Image Background View")
        title.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['white']};
                background-color: rgba(0, 0, 0, 120);
                border: 2px solid {COLORS['cyan']};
                border-radius: 8px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 16px;
            }}
        """)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Center info
        info = QLabel("Overlay Text Example\nMultiple Lines Supported")
        info.setStyleSheet(f"""
            QLabel {{
                color: {COLORS['cyan']};
                background-color: rgba(0, 0, 0, 150);
                border: 1px solid {COLORS['cyan']};
                border-radius: 6px;
                padding: 15px;
                font-size: 14px;
            }}
        """)
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        overlay_layout.addWidget(title)
        overlay_layout.addStretch()
        overlay_layout.addWidget(info, alignment=Qt.AlignmentFlag.AlignCenter)
        overlay_layout.addStretch()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # You can choose which implementation to use:
    # Option 1: Using paintEvent (recommended for better performance)
    window = BackgroundImageWidget()
    
    # Option 2: Using stylesheet background
    # window = BackgroundImageWidgetAlternative()
    
    window.show()
    sys.exit(app.exec())
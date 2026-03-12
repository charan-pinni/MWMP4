import sys
import random
import math
from PyQt6.QtCore import ( Qt, QRect, QTimer, pyqtProperty, QPropertyAnimation, QEasingCurve, QPoint, QPointF, QUrl, QRectF, QMargins,QEvent , pyqtSignal , QThread )
from PyQt6.QtWidgets import ( QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QSizePolicy ,
                             QLabel, QPushButton, QFrame, QComboBox, QLineEdit, QScrollArea, QTextEdit, QStackedWidget ,
                             QGroupBox, QSizePolicy, QProgressBar,QStackedLayout,QSizePolicy )
from PyQt6.QtGui import ( QPalette, QColor, QFont, QPainter, QPen, QBrush, QLinearGradient, QRadialGradient, QPolygon, QFontMetrics, QPainterPath, QTransform, QCursor)
from PyQt6.QtCharts import QChart, QChartView, QLineSeries, QValueAxis
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings
from DataPage.Gauges.alt import EnhancedAltitudeIndicator
from DataPage.Gauges.speedgauge import EnhancedSpeedIndicator
from DataPage.Gauges.vsi import EnhancedVSI
from DataPage.Gauges.compassgauge import FuturisticCompass
from DataPage.HUDWidget import EnhancedHUDWidget
from DataPage.Actions.actionstab import DroneControlUI
from DataPage.Actions.dataflash import FuturisticPanel
from DataPage.Actions.messagesnew import MessageViewer
from DataPage.Actions.telementrylogs import LogPlaybackUI
from DataPage.Actions.payload import TiltPanRollUI
import dronekit
import time
from dronekit import LocationGlobalRelative
from pymavlink import mavutil

class ConnectionThread(QThread):
    # Signals to communicate back to the main thread
    connection_successful = pyqtSignal(object)  # Will emit the vehicle object when connected
    connection_failed = pyqtSignal(str)  # Will emit error message on failure

    def __init__(self, connection_string):
        super().__init__()
        self.connection_string = connection_string

    def run(self):
        try:
            # Attempt to connect to the vehicle
            print(f"Connecting to vehicle on: {self.connection_string}")
            vehicle = dronekit.connect(self.connection_string ,baud=57600 , wait_ready=True, timeout=30)
            print("Connection established!")
            self.connection_successful.emit(vehicle)
        except Exception as e:
            print(f"Connection failed: {str(e)}")
            self.connection_failed.emit(str(e))

class FuturisticProgressBar(QProgressBar):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMaximumHeight(8)  # Make bars smaller
        self.setMaximumWidth(150)
        self.setTextVisible(False)
        self.setStyleSheet("""
            QProgressBar {
                border-radius: 3px;
                background-color: rgba(10, 15, 30, 120);
                margin-right: 10px;
                border: none;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                              stop:0 #00ccff, stop:0.5 #00aaff, stop:1 #0066ff);
                border-radius: 3px;
            }
        """)

class MetricWidget(QFrame):
    def __init__(self, label_text, unit="", parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        self.setStyleSheet("""
            QFrame {
                background-color: rgba(15, 20, 35, 100);
                border-radius: 10px;
                border: 1px solid rgba(0, 204, 255, 40);
            }
        """)
        
        self.setStyleSheet(self.styleSheet() + """
            QFrame {
                background-color: rgba(15, 20, 35, 150);
                border-radius: 6px;
                border: 1px solid rgba(0, 204, 255, 60);
            }
        """)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 2, 10, 2)
        
        # Label
        self.label = QLabel(label_text)
        self.label.setStyleSheet("color: #7af7ff; background: transparent; border: none;")
        self.label.setFixedWidth(100)
        
        # Value
        self.value_label = QLabel("0")
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.value_label.setStyleSheet("color: #ffffff; background: transparent; border: none; font-size: 14px; font-weight: bold;")
        self.value_label.setFixedWidth(35)
        
        # Unit
        self.unit_label = QLabel(unit)
        self.unit_label.setStyleSheet("color: #7af7ff; background: transparent; border: none;")
        self.unit_label.setFixedWidth(30)
        self.unit_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        
        # Progress Bar
        self.progress_bar = FuturisticProgressBar()
        
        layout.addWidget(self.label)
        layout.addWidget(self.progress_bar, 1)
        layout.addWidget(self.value_label)
        layout.addWidget(self.unit_label)
    
    def update_value(self, value, max_value=100):
        self.value_label.setText(f"{value}")
        self.progress_bar.setMaximum(max_value)
        self.progress_bar.setValue(value)

class SpeedGraphWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(200)
        self.max_points = 20
        self.max_airspeed_reached = 0  # Track maximum airspeed reached
        self.min_y_range = 5.0  # Minimum range to show on Y axis
        self.zoom_padding = 1.2  # 20% padding for y-axis
        
        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Title label with futuristic style
        title_label = QLabel("AIRSPEED PERFORMANCE METRICS")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            color: #00ccff;
            font-size: 12px;
            font-weight: bold;
            background-color: rgba(10, 15, 30, 120);
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
            padding: 5px;
            border-bottom: 1px solid rgba(0, 204, 255, 100);
        """)
        
        # Chart setup
        self.chart = QChart()
        self.chart.setBackgroundVisible(False)
        self.chart.setBackgroundBrush(QBrush(QColor(10, 15, 30, 150)))
        self.chart.setMargins(QMargins(5, 5, 5, 5))
        self.chart.legend().setVisible(True)
        self.chart.legend().setAlignment(Qt.AlignmentFlag.AlignBottom)
        self.chart.legend().setLabelColor(QColor("#00ccff"))
        
        # Create series for airspeed and max airspeed
        self.airspeed_series = QLineSeries()
        self.airspeed_series.setName("Airspeed (m/s)")
        
        self.max_airspeed_series = QLineSeries()
        self.max_airspeed_series.setName("Max Airspeed (m/s)")
        
        # Customize series appearance
        airspeed_pen = QPen(QColor("#00ccff"))  # Blue for airspeed
        airspeed_pen.setWidth(3)  # Increased width for better visibility
        self.airspeed_series.setPen(airspeed_pen)
        
        max_pen = QPen(QColor("#ff5500"))  # Orange for max airspeed
        max_pen.setWidth(2)
        max_pen.setStyle(Qt.PenStyle.DashLine)  # Use dashed line for max airspeed
        self.max_airspeed_series.setPen(max_pen)
        
        # Initialize with minimal data to ensure chart displays correctly
        for i in range(10):
            self.airspeed_series.append(i, 0)
            self.max_airspeed_series.append(i, 0)
        
        # Add series to the chart
        self.chart.addSeries(self.airspeed_series)
        self.chart.addSeries(self.max_airspeed_series)
        
        # Setup X axis (time axis)
        self.axis_x = QValueAxis()
        self.axis_x.setRange(0, self.max_points-1)
        self.axis_x.setLabelFormat("%d s")  # Show as seconds
        self.axis_x.setLabelsColor(QColor("#aaccff"))
        self.axis_x.setGridLineVisible(True)
        self.axis_x.setGridLineColor(QColor(255, 255, 255, 30))
        self.axis_x.setLinePenColor(QColor("#aaccff"))
        self.axis_x.setTitleText("Time (seconds)")
        self.axis_x.setTitleVisible(True)
        self.axis_x.setTitleBrush(QColor("#aaccff"))
        
        # Setup Y axis (speed axis)
        self.axis_y = QValueAxis()
        self.axis_y.setRange(0, 10)  # Start with a reasonable range for m/s
        self.axis_y.setLabelFormat("%.1f")  # Show decimal precision for better zoom view
        self.axis_y.setLabelsColor(QColor("#aaccff"))
        self.axis_y.setGridLineVisible(True)
        self.axis_y.setGridLineColor(QColor(255, 255, 255, 30))
        self.axis_y.setLinePenColor(QColor("#aaccff"))
        self.axis_y.setTitleText("Speed (m/s)")
        self.axis_y.setTitleVisible(True)
        self.axis_y.setTitleBrush(QColor("#aaccff"))
        
        # Attach axes to chart
        self.chart.addAxis(self.axis_x, Qt.AlignmentFlag.AlignBottom)
        self.chart.addAxis(self.axis_y, Qt.AlignmentFlag.AlignLeft)
        
        # Attach series to axes
        self.airspeed_series.attachAxis(self.axis_x)
        self.airspeed_series.attachAxis(self.axis_y)
        self.max_airspeed_series.attachAxis(self.axis_x)
        self.max_airspeed_series.attachAxis(self.axis_y)
        
        # Create chart view
        self.chart_view = QChartView(self.chart)
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.chart_view.setStyleSheet("background: transparent; border: 1px solid rgba(0, 204, 255, 100); border-radius: 6px;")
        
        # Add to layout
        layout.addWidget(title_label)
        layout.addWidget(self.chart_view)
        
        # Setup timer for updating data
        self.speed_chart_timer = QTimer(self)
        self.speed_chart_timer.timeout.connect(self.update_speed_data)
        self.speed_chart_timer.start(1000)  # Update every second
        
        # Track if we're in auto-zoom mode
        self.auto_zoom = True
        
        # Store recent values for zoom calculations
        self.recent_values = []
        self.max_recent_values = 5  # Number of recent values to consider for zoom

    def update_speed_data(self):
        """Update chart with real vehicle data: airspeed and max airspeed reached"""
        try:
            # Calculate next X value
            if self.airspeed_series.count() == 0:
                new_x = 0
            else:
                last_point = self.airspeed_series.points()[-1]
                new_x = last_point.x() + 1
            
            # Get current airspeed from vehicle
            current_airspeed = 0
            if hasattr(self, 'vehicle') and self.vehicle:
                try:
                    # Try to get airspeed directly
                    try:
                        current_airspeed = self.vehicle.airspeed
                        # print(f"Chart update - Current airspeed: {current_airspeed} m/s")
                    except Exception as e:
                        print(f"Chart failed to get airspeed: {e}")
                    
                    # Fallback to VFR_HUD data if available
                    if current_airspeed == 0 and hasattr(self.parent(), 'vfr_hud_data') and self.parent().vfr_hud_data:
                        if 'airspeed' in self.parent().vfr_hud_data:
                            current_airspeed = self.parent().vfr_hud_data['airspeed']
                    
                    # Ensure minimum value for visibility
                    current_airspeed = max(0, current_airspeed)  # Allow zero for current speed
                    
                except Exception as e:
                    print(f"Error getting airspeed data for chart: {str(e)}")
                    import traceback
                    traceback.print_exc()
            else:
                # Try to get data from parent DataPage
                try:
                    if hasattr(self.parent(), 'metrics') and "Air Speed" in self.parent().metrics:
                        # Get value from metrics display which should already be updated
                        current_airspeed = self.parent().metrics["Air Speed"].value
                        print(f"Got airspeed from metrics: {current_airspeed}")
                except Exception as e:
                    print(f"Failed to get airspeed from metrics: {e}")
            
            # Update max airspeed reached if current is higher
            if current_airspeed > self.max_airspeed_reached:
                self.max_airspeed_reached = current_airspeed
            
            # Store recent values for zoom calculations
            self.recent_values.append(current_airspeed)
            if len(self.recent_values) > self.max_recent_values:
                self.recent_values.pop(0)
            
            # Update chart series with real data
            self.airspeed_series.append(new_x, current_airspeed)
            self.max_airspeed_series.append(new_x, self.max_airspeed_reached)
            
            # Update series names with current values
            self.airspeed_series.setName(f"CruiseSpeed: {current_airspeed:.1f} m/s")
            self.max_airspeed_series.setName(f"Max: {self.max_airspeed_reached:.1f} m/s")
            
            # Remove oldest points if we exceed max_points
            if self.airspeed_series.count() > self.max_points:
                self.airspeed_series.removePoints(0, 1)
                self.max_airspeed_series.removePoints(0, 1)
            
            # Slide the X axis window to show the latest data
            self.axis_x.setRange(new_x - (self.max_points-1), new_x)
            
            # Dynamically adjust Y axis range for better visualization
            if self.auto_zoom:
                self.adjust_y_axis_zoom(current_airspeed)
                
        except Exception as e:
            print(f"Critical error in update_speed_data: {e}")
            import traceback
            traceback.print_exc()
    
    def adjust_y_axis_zoom(self, current_airspeed):
        """
        Dynamically adjust the Y-axis zoom based on current values and whether 
        values are close together or spread apart.
        """
        try:
            # Calculate min and max values in view
            if len(self.recent_values) > 0:
                min_recent = min(self.recent_values)
                max_recent = max(self.recent_values)
            else:
                min_recent = 0
                max_recent = current_airspeed
            
            # Also consider the max airspeed reached
            max_value = max(max_recent, self.max_airspeed_reached)
            
            # Determine if we need to zoom in (when values are close)
            values_are_close = abs(self.max_airspeed_reached - current_airspeed) < 1.0
            
            # Calculate desired range
            if values_are_close:
                # If values are close, zoom in to show detail
                # but ensure minimum range for visibility
                value_range = max(self.min_y_range, abs(max_value - min_recent) * 2)
                
                # Center the range around the current values
                center = (max_value + min_recent) / 2
                min_y = max(0, center - value_range/2)
                max_y = center + value_range/2
            else:
                # Normal range with padding
                min_y = 0  # Always start at zero for speed
                max_y = max_value * self.zoom_padding
                
                # Ensure minimum range
                if max_y - min_y < self.min_y_range:
                    max_y = min_y + self.min_y_range
            
            # Apply smoothing to avoid abrupt changes
            current_min = self.axis_y.min()
            current_max = self.axis_y.max()
            
            smooth_min = current_min * 0.8 + min_y * 0.2
            smooth_max = current_max * 0.8 + max_y * 0.2
            
            # Only update if change is significant
            if abs(smooth_max - current_max) > 0.5 or abs(smooth_min - current_min) > 0.5:
                # Round values for cleaner display
                new_min = max(0, round(smooth_min * 2) / 2)  # Round to nearest 0.5
                new_max = round(smooth_max * 2) / 2  # Round to nearest 0.5
                
                # Ensure minimum range
                if new_max - new_min < self.min_y_range:
                    new_max = new_min + self.min_y_range
                
                # print(f"Adjusting Y axis zoom: {new_min} to {new_max}")
                self.axis_y.setRange(new_min, new_max)
        
        except Exception as e:
            print(f"Error adjusting Y axis zoom: {e}")
            
    def toggle_auto_zoom(self, enabled=None):
        """Toggle auto-zoom feature. If enabled is None, it toggles the current state."""
        if enabled is None:
            self.auto_zoom = not self.auto_zoom
        else:
            self.auto_zoom = enabled
        return self.auto_zoom

class FuturisticComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(28)
        self.setStyleSheet("""
            QComboBox {
                background-color: rgba(10, 20, 40, 180);
                color: #00ccff;
                border: 1px solid #00ccff;
                border-radius: 5px;
                padding: 2px 10px;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 20px;
                border-left: 1px solid #00ccff;
                border-top-right-radius: 5px;
                border-bottom-right-radius: 5px;
                background: rgba(0, 80, 120, 180);
            }
            QComboBox:hover {
                border: 1px solid #00eeff;
            }
            QComboBox QAbstractItemView {
                background-color: rgba(10, 20, 40, 230);
                color: #00ccff;
                selection-background-color: rgba(0, 120, 180, 180);
                selection-color: white;
                border: 1px solid #00ccff;
            }
        """)

class FuturisticMessageBox(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QTextEdit {
                background-color: rgba(5, 10, 20, 180);
                color: #aaccff;
                border: 1px solid rgba(0, 204, 255, 100);
                border-radius: 6px;
                padding: 5px;
            }
            QScrollBar:vertical {
                background: rgba(10, 20, 40, 100);
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: rgba(0, 120, 180, 150);
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
class DropdownPanel(QWidget):
    def __init__(self, title, content_widget, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QWidget {
                background-color: rgba(10, 15, 30, 160);  /* Increased opacity */
                border: 2px solid rgba(0, 204, 255, 120); /* Stronger border */
                border-radius: 10px; /* Increased radius */
            }
            QPushButton {
                color: #00ccff;
                background-color: rgba(10, 15, 30, 180); /* Darker background */
                border: 1px solid rgba(0, 204, 255, 100); /* Brighter border */
                border-radius: 6px; /* Larger radius */
                padding: 8px; /* More padding */
                text-align: left;
                font-weight: bold;
                font-size: 14px; /* Increased font size */
            }
            QPushButton:hover {
                background-color: rgba(15, 25, 40, 200);
                border: 1px solid rgba(0, 230, 255, 150);
            }
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: rgba(0, 20, 40, 100);
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: rgba(0, 204, 255, 150);
                border-radius: 5px;
                min-height: 20px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        self.title = title
        self.content_widget = content_widget
        self.is_expanded = False
        
        # Save original parent of content widget
        self.original_parent = content_widget.parent()
        
        # Main layout
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(4, 4, 4, 4) # Slightly larger margins
        self.main_layout.setSpacing(2)
        
        # Header button
        self.header_button = QPushButton(f"▼ {title}")
        self.header_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.header_button.clicked.connect(self.toggle_content)
        self.header_button.setMinimumHeight(36) # Taller header button
        self.main_layout.addWidget(self.header_button)
        
        # Create a scroll area for the content
        self.scroll_area = QScrollArea(self)  # Parent it directly to self
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # Detach content from its parent and add to scroll area
        content_widget.setParent(None)  # Safely detach
        self.scroll_area.setWidget(content_widget)
        self.main_layout.addWidget(self.scroll_area)
        
        # Initially expanded
        self.is_expanded = True
    
    def toggle_content(self):
        print("This is header button")
        if self.is_expanded:
            self.collapse()
        else:
            self.expand()
    
    def expand(self):
        self.is_expanded = True
        self.scroll_area.setVisible(True)
        self.header_button.setText(f"▼ {self.title}")
        self.setMaximumHeight(16777215)  # QWIDGETSIZE_MAX
    
    def collapse(self):
        self.is_expanded = False
        self.scroll_area.setVisible(False)
        self.header_button.setText(f"► {self.title}")
        self.setMaximumHeight(self.header_button.height() + 8)  # Just enough for the header
        
    def __del__(self):
        # Safely handle deletion by re-parenting content widget if needed
        if self.content_widget and self.original_parent and not self.original_parent.isDestroyed():
            try:
                self.content_widget.setParent(self.original_parent)
            except:
                # In case original parent is gone, don't crash
                pass
                    
class DataPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("background-color: #050a14;")
        
        # Create panels first
        self.left_panel = self.create_left_panel()
        self.message_viewer = MessageViewer()
        self.right_panel = self.create_right_panel(self.message_viewer)
        self.center_panel = self.create_center_panel()  # Use the new method
        self.status_thread = None
        
        # Create map view as a persistent widget
        self.map_container = QWidget(self)
        self.map_layout = QVBoxLayout(self.map_container)
        self.map_layout.setContentsMargins(0, 0, 0, 0)
        self.map_view = None  # We'll create it when needed
        
        # Initial setup - unsplit mode
        self.is_split = False
        self.setup_unsplit_layout()

        # Timer for UI updates
        self.timer = QTimer(self)
        self.vehicle = None
        # self.timer.timeout.connect(self.update_ui)
        self.timer.start(15)  # Update every 10ms for smooth animations
    
    def eventFilter(self, obj, event):
        # Allow map interaction when clicking on transparent areas
        if event.type() == QEvent.Type.MouseButtonPress and obj == self.content_overlay:
            # Get mouse position
            pos = event.pos()
            # Check if click is on a child widget
            child = self.content_overlay.childAt(pos)
            if not child:
                # Pass event to map if no UI element was clicked
                return True
        return super().eventFilter(obj, event)
    
    def handle_status_message(self, text, severity):
        print(f"DEBUG: handle_status_message called with text: {text}, severity: {severity}")
        self.message_viewer.add_new_msg(text, severity)
        
    def handle_status_thread_error(self, error_msg):
        # Handle connection errors from the status thread
        self.message_viewer.add_new_msg(f"Status thread error: {error_msg}", 3)  # Error severity

    def setup_unsplit_layout(self):
        
        # Clear any existing layout
        if self.layout():
            # IMPORTANT: Remove the map_container from the layout to prevent deletion
            if self.map_container and self.map_container.parent() == self:
                self.layout().removeWidget(self.map_container)
            
            # Just clear the layout but don't delete widgets
            while self.layout().count():
                item = self.layout().takeAt(0)
                if item.widget() and item.widget() != self.map_container:
                    item.widget().setParent(None)  # Detach but don't delete
            
            # Clean up the layout
            old_layout = self.layout()
            QWidget().setLayout(old_layout)
            
        # Create base layout for the entire widget
        base_layout = QGridLayout(self)
        base_layout.setContentsMargins(0, 0, 0, 0)
        base_layout.setSpacing(0)
        
        # Add map container as background (spans entire widget)
        base_layout.addWidget(self.map_container, 0, 0)
        
        # Create main content widget with transparent background
        content_widget = QWidget()
        content_widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        content_widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        
        # Create horizontal layout for the main panels
        main_layout = QHBoxLayout(content_widget)
        main_layout.setSpacing(10)  # Add some spacing between panels
        main_layout.setContentsMargins(5, 5, 5, 5)
        
        # Set attributes for click handling on panels
        self.left_panel.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self.right_panel.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self.center_panel.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        
        # Add panels to horizontal layout with appropriate width ratios
        main_layout.addWidget(self.left_panel, 20)  # 20% width
        main_layout.addWidget(self.center_panel, 60)  # 60% width
        main_layout.addWidget(self.right_panel, 20)  # 20% width
        
        # Add content overlay on top of map
        base_layout.addWidget(content_widget, 0, 0)
        
        # Store reference to content for later
        self.content_overlay = content_widget
        self.main_layout = main_layout
        
        # Install event filter for handling mouse events
        self.content_overlay.installEventFilter(self)

    def create_left_panel(self):
        left_panel = QWidget(self)
        left_layout = QVBoxLayout(left_panel)
        left_panel.setMinimumHeight(100)
        left_panel.setMaximumWidth(300)
        left_layout.setSpacing(10)
        left_layout.setContentsMargins(5, 5, 5, 5)
        self.create_flight_metrics(left_layout)
        self.create_speed_graph(left_layout)
        
        self.create_system_connection(left_layout)
        left_panel.setStyleSheet("""
            QWidget {
                background-color: rgba(5, 15, 35, 170);
                border-radius: 12px;
                border: 1px solid rgba(0, 220, 255, 100);
            }
            QLabel {
                color: #00e6ff;
                font-family: 'Segoe UI', Arial;
                font-weight: bold;
            }
            QFrame {
                border: 1px solid rgba(0, 180, 255, 80);
                border-radius: 8px;
            }
        """)
        return left_panel

    def create_right_panel(self ,x):
        right_panel = QWidget(self)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setSpacing(5)
        right_panel.setMinimumHeight(280)
        right_panel.setMinimumWidth(400)
        right_layout.setContentsMargins(5, 5, 5, 5)
        
        # Create and add HUD to the right panel instead of gauges
        self.right_hud = EnhancedHUDWidget(self)
        self.right_hud.setMinimumHeight(300)
        right_layout.addWidget(self.right_hud)
        
        # Keep the other elements
        self.create_action_dropdown(right_layout , x)
        # self.create_message_box(right_layout)
        
        right_panel.setStyleSheet("""
            QWidget {
                background-color: rgba(8, 18, 38, 160);
                border-radius: 15px;
                border: 1px solid rgba(40, 200, 255, 120);
            }
            QLabel {
                color: #40f0ff;
                font-family: 'Segoe UI', Arial;
                font-weight: bold;
            }
            QFrame {
                background-color: rgba(15, 30, 55, 130);
                border: 1px solid rgba(0, 170, 255, 90);
                border-radius: 10px;
            }
            QPushButton {
                background-color: rgba(0, 120, 200, 150);
                color: #ffffff;
                border-radius: 6px;
                padding: 5px;
                border: 1px solid rgba(0, 200, 255, 100);
            }
            QPushButton:hover {
                background-color: rgba(0, 140, 230, 180);
                border: 1px solid rgba(60, 220, 255, 150);
            }
        """)
        return right_panel
    
    def create_center_panel(self):
        from DataPage.map_widget import MapWidget
        
        # Create a container for the map and controls
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create and add map widget
        self.map_widget = MapWidget()
        layout.addWidget(self.map_widget)
        
        
        # Register map widget to receive UI updates
        if not hasattr(self, 'ui_update_connections'):
            self.ui_update_connections = []
        
        # Add a function to update the map with telemetry data
        def update_map_from_telemetry():
            if hasattr(self, 'current_location') and self.current_location:
                self.update_map_vehicle_location()
        
        self.ui_update_connections.append(update_map_from_telemetry)
        
        return container


    def create_system_connection(self, layout):
        connection_frame = QFrame()
        connection_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(15, 20, 35, 100);
                border-radius: 8px;
                border: 1px solid rgba(0, 204, 255, 60);
            }
        """)
        
        connection_layout = QVBoxLayout(connection_frame)
        connection_layout.setContentsMargins(10, 10, 10, 10)
        connection_layout.setSpacing(8)
        
        title_label = QLabel("SYSTEM CONNECTION")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            color: #00ccff;
            font-size: 12px;
            font-weight: bold;
            background-color: rgba(10, 15, 30, 120);
            border-radius: 4px;
            padding: 3px;
        """)
        connection_layout.addWidget(title_label)
        
        # Protocol row
        protocol_row = QHBoxLayout()
        protocol_label = QLabel("Protocol:")
        protocol_label.setStyleSheet("color: #7af7ff;")
        self.protocol_combo = FuturisticComboBox()
        self.protocol_combo.addItems(["TCP", "UDP", "COM3", "COM2","COM5"])
        self.protocol_combo.setMinimumWidth(150)  # Set width to prevent collapsing
        protocol_row.addWidget(protocol_label)
        protocol_row.addWidget(self.protocol_combo)
        connection_layout.addLayout(protocol_row)
        
        # Port row
        port_row = QHBoxLayout()
        port_label = QLabel("Baud:")
        port_label.setStyleSheet("color: #7af7ff;")
        self.port_combo = FuturisticComboBox()
        self.port_combo.addItems(["57600", "115599", "112345" ])
        self.port_combo.setMinimumWidth(150)  # Set width to prevent collapsing
        port_row.addWidget(port_label)
        port_row.addWidget(self.port_combo)
        connection_layout.addLayout(port_row)
        
        # Add connect button
        self.connect_button = QPushButton("Connect")
        self.connect_button.clicked.connect(self.connection_logic )
        self.connect_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 80, 120, 180);
                color: #00ccff;
                border: 1px solid #00ccff;
                border-radius: 4px;
                padding: 5px 15px;
                font-weight: bold;
                min-height: 25px;
            }
            QPushButton:hover {
                background-color: rgba(0, 100, 150, 200);
                border: 1px solid #50e6ff;
                color: #50e6ff;
            }
            QPushButton:pressed {
                background-color: rgba(0, 60, 100, 220);
                border: 1px solid #00a0e0;
            }
        """)
        
        # Button layout to center the button
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(self.connect_button)
        button_layout.addStretch()
        
        # Add some spacing before the button
        connection_layout.addSpacing(5)
        connection_layout.addLayout(button_layout)
        connection_layout.addStretch()
        layout.addWidget(connection_frame)
    def connection_logic(self):
        connection_string = 'tcp:127.0.0.1:5763'
        self.connect_button.setEnabled(False)
        self.connect_button.setText("Connecting...")
        
        # Store reference to previous thread if it exists
        if hasattr(self, 'connection_thread') and self.connection_thread:
            # Disconnect any existing signals
            try:
                self.connection_thread.connection_successful.disconnect()
                self.connection_thread.connection_failed.disconnect()
            except:
                pass
            
            # Wait for thread to finish if it's still running
            if self.connection_thread.isRunning():
                self.connection_thread.quit()
                self.connection_thread.wait()
        
        # Create new connection thread
        selected_protocol = self.protocol_combo.currentText()
        selected_baud = self.port_combo.currentText()
        print(selected_protocol,selected_baud)
        if selected_protocol == "COM5":
            self.connection_thread = ConnectionThread("COM5")
        else:
            self.connection_thread = ConnectionThread("tcp:127.0.0.1:5763")
        self.connection_thread.connection_successful.connect(self.on_connection_success)
        self.connection_thread.connection_failed.connect(self.on_connection_failure)
        self.connection_thread.start()

    def on_connection_success(self, vehicle):
        self.vehicle = vehicle
        self.connect_button.setText("Disconnect")
        self.connect_button.setEnabled(True)
        
        try:
            self.connect_button.clicked.disconnect()
        except:
            pass
        self.connect_button.clicked.connect(self.disconnect_logic)
        
        if self.vehicle.location and self.vehicle.location.global_relative_frame:
            self.current_location = self.vehicle.location.global_relative_frame
        else:
            self.current_location = None
        
        self.home_location = self.vehicle.home_location
        
        self.last_altitude = 0
        self.last_altitude_time = time.time()
        
        self.waypoints = []
        self.current_waypoint_index = 0
        
        self.setup_vehicle_listeners()
        self.start_ui_updates()
        self.setup_mission_monitoring()
            

    def setup_vehicle_listeners(self):
        """
        Sets up critical vehicle attribute listeners
        Separating this makes debugging easier
        """
        outer_self = self
        if not self.vehicle:
            return
        
        # Setup current location listener
        @self.vehicle.on_attribute('location.global_relative_frame')
        def location_callback(self, attr_name, value):
            # Store the current location explicitly
            self.current_location = value
            
            # Print occasional updates (every 5 seconds)
            if not hasattr(self, '_last_loc_print_time'):
                self._last_loc_print_time = 0
            
            current_time = time.time()
            if current_time - self._last_loc_print_time > 5:
                self._last_loc_print_time = current_time
                # print(f"Location: lat={value.lat}, lon={value.lon}, alt={value.alt}")
        
        # Setup groundspeed listener for debugging
        @self.vehicle.on_attribute('groundspeed')
        def groundspeed_callback(self, attr_name, value):
            # Print occasional updates (every 5 seconds)
            if not hasattr(self, '_last_speed_print_time'):
                self._last_speed_print_time = 0
            
            current_time = time.time()
            if current_time - self._last_speed_print_time > 5:
                self._last_speed_print_time = current_time
                # print(f"Groundspeed: {value} m/s ({value * 3.6} km/h)")
        
        # Setup home location listener
        @self.vehicle.on_attribute('home_location')
        def home_location_callback(self, attr_name, value):
            self.home_location = value

        # Setup climb rate listener
        @self.vehicle.on_attribute('velocity')
        def climb_rate_callback(self, attr_name, value):
            # value is a 3-element list: [vx, vy, vz]
            vz = value[2]  # Downward velocity in m/s (positive = descending)
            
            # Convert to climb rate (positive when climbing)
            climb_rate = -vz  # In m/s

            # Print occasional updates (every 5 seconds)
            if not hasattr(self, '_last_climb_print_time'):
                self._last_climb_print_time = 0
            
            current_time = time.time()
            if current_time - self._last_climb_print_time > 5:
                self._last_climb_print_time = current_time
                print(f"Climb Rate: {climb_rate:.2f} m/s")

        # Setup statustext listener
        @self.vehicle.on_message('STATUSTEXT')
        def statustext_callback(self, name, message ):
            # Adjust severity mapping as needed
            severity_map = {
                0: 1,  # Emergency
                1: 2,  # Alert
                2: 3,  # Critical
                3: 4,  # Error
                4: 5,  # Warning
                5: 6,  # Notice
                6: 7,  # Info
                7: 8   # Debug
            }
            
            severity = severity_map.get(message.severity, 5)
            print(f"[Severity {severity}] {str(message.text)}")
            outer_self.message_viewer.add_new_msg(message.text, severity)
            

    def setup_mission_monitoring(self):
        """Set up listeners for mission and location data"""
        if not self.vehicle:
            return
            
        # Get home location
        if self.vehicle.home_location:
            self.home_location = self.vehicle.home_location
            # Update map with home location
            self.update_map_home_location()
        else:
            # Wait for home location to be available (vehicle may not have GPS lock yet)
            @self.vehicle.on_attribute('home_location')
            def home_location_callback(self, attr_name, value):
                self.home_location = value
                # Update map with home location
                self.update_map_home_location()
        
        # Set up vehicle location listener
        @self.vehicle.on_attribute('location.global_relative_frame')
        def location_callback(self, attr_name, value):
            self.current_location = value
        
        # Set up waypoint reached listener
        @self.vehicle.on_message('MISSION_ITEM_REACHED')
        def waypoint_reached_callback(self, name, message):
            # Update current waypoint index
            self.current_waypoint_index = message.seq
            
            # Update current waypoint on map
            if hasattr(self, 'map_widget'):
                self.map_widget.set_current_waypoint(self.current_waypoint_index)
        
        # Download mission
        self.download_mission()
        
        # Set up mission listener for future changes
        @self.vehicle.on_message('MISSION_ACK')
        def mission_ack_callback(self, name, message):
            # Mission has been updated - download it again
            self.download_mission()

    def update_map_home_location(self):
        """Update map with home location"""
        if hasattr(self, 'map_widget') and self.home_location:
            self.map_widget.set_home_position(
                self.home_location.lat,
                self.home_location.lon
            )
            # Fit map to include all points
            self.map_widget.fit_all_points()

    def update_map_vehicle_location(self):
        """Update map with vehicle location"""
        if hasattr(self, 'map_widget') and self.current_location:
            self.map_widget.update_drone_position(
                self.current_location.lat,
                self.current_location.lon
            )

    def download_mission(self):
        """Download current mission and save waypoints"""
        if not self.vehicle:
            return
            
        print("Downloading mission...")
        # Download commands
        cmds = self.vehicle.commands
        cmds.download()
        cmds.wait_ready()
        
        # Save waypoints
        self.waypoints = []
        
        # Get the total count before iterating
        count = cmds.count
        print(f"Total mission items: {count}")
        
        for i in range(0, count):
            try:
                cmd = cmds[i]
                # Check if it's a navigation command
                if cmd.command in [16, 22, 82, 21]:  # MAV_CMD_NAV_WAYPOINT, MAV_CMD_NAV_TAKEOFF, MAV_CMD_NAV_SPLINE_WAYPOINT, MAV_CMD_NAV_LAND
                    wp = {
                        'index': i,
                        'command': cmd.command,
                        'location': LocationGlobalRelative(cmd.x, cmd.y, cmd.z),
                        'param1': cmd.param1,
                        'param2': cmd.param2,
                        'param3': cmd.param3,
                        'param4': cmd.param4
                    }
                    self.waypoints.append(wp)
                    print(f"Added waypoint {i}: lat={cmd.x}, lon={cmd.y}, alt={cmd.z}")
            except Exception as e:
                print(f"Error processing waypoint {i}: {e}")
        
        print(f"Downloaded {len(self.waypoints)} waypoints")
        
        # Update map with waypoints
        self.update_map_waypoints()

    def update_map_waypoints(self):
        """Update map with current waypoints"""
        if hasattr(self, 'map_widget') and self.waypoints:
            # Convert waypoints to format expected by map widget
            map_waypoints = []
            for wp in self.waypoints:
                map_waypoints.append({
                    'lat': wp['location'].lat,
                    'lng': wp['location'].lon,
                    'alt': wp['location'].alt
                })
            
            # Update map
            self.map_widget.add_waypoints(map_waypoints)
            
            # Set current waypoint if applicable
            if hasattr(self, 'current_waypoint_index'):
                self.map_widget.set_current_waypoint(self.current_waypoint_index)
            
            # Fit all points on map
            self.map_widget.fit_all_points()
    

    def on_connection_failure(self, error_message):
        self.connect_button.setText("Connect")
        self.connect_button.setEnabled(True)
        print(f"Connection failed: {error_message}")
        
        # Clean up the thread
        if hasattr(self, 'connection_thread') and self.connection_thread:
            self.connection_thread.quit()
            self.connection_thread = None
        
        # Reset mission monitoring variables
        self.waypoints = []
        self.current_waypoint_index = 0
        self.current_location = None
        self.home_location = None
        
        # Update the UI with zeros
        self.update_ui()
        
        # Clear map data
        if hasattr(self, 'map_widget'):
            # Reset the map (add a reset method to MapWidget if needed)
            self.map_widget.add_waypoints([])
            self.map_widget.fit_all_points()


    def disconnect_logic(self):
        if self.vehicle:
            # Stop UI updates
            self.stop_ui_updates()
            
            # Reset mission monitoring variables
            self.waypoints = []
            self.current_waypoint_index = 0
            self.current_location = None
            self.home_location = None
            
            # Close vehicle connection
            self.vehicle.close()
            self.vehicle = None
            self.connect_button.setText("Connect")
            
            # Properly disconnect and reconnect signals
            try:
                self.connect_button.clicked.disconnect()
            except:
                pass
            self.connect_button.clicked.connect(self.connection_logic)
            
            # Update UI with zeros
            self.update_ui()
            
            # Clear map data
            if hasattr(self, 'map_widget'):
                # Reset the map
                self.map_widget.add_waypoints([])
                self.map_widget.fit_all_points()
        
        # Clean up the thread
        if hasattr(self, 'connection_thread') and self.connection_thread:
            try:
                self.connection_thread.connection_successful.disconnect()
                self.connection_thread.connection_failed.disconnect()
            except:
                pass
            
            if self.connection_thread.isRunning():
                self.connection_thread.quit()
                self.connection_thread.wait()
            
            self.connection_thread = None


    def show_message_panel(self):
        """Show the message viewer panel in the stacked widget"""
        message_panel_index = 1  # Assuming message viewer is at index 1
        action_dropdown = self.findChild(QComboBox)  # Find the action dropdown
        if action_dropdown:
            action_dropdown.setCurrentIndex(message_panel_index)
        else:
            self.action_stack.setCurrentIndex(message_panel_index)

    def update_ui(self):
        try:
            # Add VFR_HUD message listener if not already added
            if not hasattr(self, 'vfr_hud_data'):
                self.vfr_hud_data = {}
                
                # Define the listener function for VFR_HUD
                @self.vehicle.on_message('VFR_HUD')
                def listener(self, name, message):
                    self.vfr_hud_data = {
                        'airspeed': message.airspeed,
                        'groundspeed': message.groundspeed,
                        'heading': message.heading,
                        'throttle': message.throttle,
                        'alt': message.alt,
                        'climb': message.climb
                    }
            
            # Initialize data dictionary for HUD
            hud_data = {
                'heading': 0,
                'pitch': 0,
                'roll': 0,
                'airspeed': 0,
                'groundspeed': 0,
                'alt': 0,
                'relative_alt': 0,
                'battery': 0,
                'mode': "DISARMED",
                'climb': 0  # Add climb for VSI
            }
            
            # Send status text if available
            if hasattr(self, 'vehicle') and self.vehicle:
                try:
                    # Check if vehicle has a statustext method or attribute
                    statustext = getattr(self.vehicle, 'STATUSTEXT', None)
                    
                    if statustext is not None:
                        # Try different ways of accessing the text
                        if hasattr(statustext, 'text'):
                            text = statustext.text
                        elif hasattr(statustext, 'message'):
                            text = statustext.message
                        else:
                            text = str(statustext)
                        
                        # Determine severity, default to 5 if not available
                        severity = getattr(statustext, 'severity', 5) if hasattr(statustext, 'severity') else 5
                        
                        # Ensure we have a non-empty text
                        if text and text.strip():
                            print(f"[Status {severity}] {text}")
                except Exception as e:
                    print(f"Error processing statustext: {e}")
                
                if self.vehicle.location and self.vehicle.location.global_relative_frame:
                    self.current_location = self.vehicle.location.global_relative_frame
                    
                    hud_data['lat'] = self.current_location.lat
                    hud_data['lon'] = self.current_location.lon
                
                if not self.home_location and self.vehicle.home_location:
                    self.home_location = self.vehicle.home_location
                    self.update_map_home_location()
                
                if hasattr(self, 'metrics'):
                    try:
                        try:
                            ground_speed_raw = 0
                            air_speed_raw = 0
                            ground_speed_raw = self.vehicle.groundspeed
                            air_speed_raw = self.vehicle.airspeed
                            
                            if hasattr(self, 'vfr_hud_data') and self.vfr_hud_data:
                                if 'groundspeed' in self.vfr_hud_data:
                                    ground_speed_raw = self.vfr_hud_data['groundspeed']
                                if 'airspeed' in self.vfr_hud_data:
                                    air_speed_raw = self.vfr_hud_data['airspeed']
                            
                            ground_speed = max(1, int(ground_speed_raw))  
                            air_speed = max(1, int(air_speed_raw))
                            
                            hud_data['groundspeed'] = ground_speed
                            hud_data['airspeed'] = air_speed
                            
                        except Exception as e:
                            print(f"Speed data error: {e}")
                            ground_speed = 1  
                            air_speed = 1     
                        
                        try:
                            if self.vehicle.location and self.vehicle.location.global_relative_frame:
                                altitude = int(self.vehicle.location.global_relative_frame.alt)
                                hud_data['alt'] = altitude
                                hud_data['relative_alt'] = altitude 
                            else:
                                altitude = 0
                        except (AttributeError, TypeError) as e:
                            print(f"Altitude data error: {e}")
                            altitude = 0
                        
                        try:
                            yaw = (int(self.vehicle.attitude.yaw * 57.2958) + 360 ) % 360 
                            hud_data['heading'] = yaw
                        except (AttributeError, TypeError) as e:
                            print(f"Heading data error: {e}")
                            yaw = 0
                        
                        # Get pitch and roll for HUD
                        try:
                            pitch = int(self.vehicle.attitude.pitch * 57.2958)  # Convert radians to degrees
                            roll = int(self.vehicle.attitude.roll * 57.2958)  # Convert radians to degrees
                            hud_data['pitch'] = pitch
                            hud_data['roll'] = roll
                        except (AttributeError, TypeError) as e:
                            print(f"Pitch/Roll data error: {e}")
                        
                        # Get battery data
                        try:
                            if hasattr(self.vehicle, 'battery') and self.vehicle.battery:
                                hud_data['battery'] = self.vehicle.battery.level if hasattr(self.vehicle.battery, 'level') else 0
                        except (AttributeError, TypeError) as e:
                            print(f"Battery data error: {e}")
                        
                        # Get flight mode
                        try:
                            if hasattr(self.vehicle, 'mode'):
                                hud_data['mode'] = self.vehicle.mode.name
                        except (AttributeError, TypeError) as e:
                            print(f"Mode data error: {e}")
                        
                        # Calculate distances only if we have valid locations
                        if self.current_location:
                            dist_to_wp = self.calculate_dist_to_wp()
                            dist_to_home = self.calculate_dist_to_mav()
                        else:
                            dist_to_wp = 0
                            dist_to_home = 0
                        
                        # Calculate vertical speed (m/s) if not available from VFR_HUD
                        if hasattr(self, 'vfr_hud_data') and self.vfr_hud_data and 'climb' in self.vfr_hud_data:
                            vertical_speed = self.vfr_hud_data['climb']
                            hud_data['climb'] = vertical_speed
                        else:
                            # Use the calculated method as fallback
                            if not hasattr(self, 'last_altitude'):
                                self.last_altitude = altitude
                                self.last_altitude_time = time.time()
                                vertical_speed = 0
                            else:
                                current_time = time.time()
                                time_diff = current_time - self.last_altitude_time
                                if time_diff > 0:
                                    vertical_speed = int((altitude - self.last_altitude) / time_diff)
                                    self.last_altitude = altitude
                                    self.last_altitude_time = current_time
                                else:
                                    vertical_speed = 0
                            
                            hud_data['climb'] = vertical_speed
                        
                        # Update metrics display - ensure all values are integers
                        self.metrics["Ground Speed"].update_value(ground_speed, 50)
                        self.metrics["Altitude"].update_value(altitude, 150)
                        self.metrics["Yaw"].update_value(yaw, 360)
                        self.metrics["Dist to WP"].update_value(dist_to_wp, 500)
                        self.metrics["Dist to MAV"].update_value(dist_to_home, 1000)
                        self.metrics["Vertical Speed"].update_value(vertical_speed, 15)
                        
                        # Add airspeed metric if it doesn't already exist
                        if "Air Speed" in self.metrics:
                            self.metrics["Air Speed"].update_value(air_speed, 50)
                        
                    except Exception as e:
                        print(f"Metrics update error: {e}")
            else:
                # If not connected, set all values to zero
                if hasattr(self, 'metrics'):
                    try:
                        self.metrics["Ground Speed"].update_value(0, 150)
                        self.metrics["Altitude"].update_value(0, 2000)
                        self.metrics["Yaw"].update_value(0, 180)
                        self.metrics["Dist to WP"].update_value(0, 1000)
                        self.metrics["Dist to MAV"].update_value(0, 500)
                        self.metrics["Vertical Speed"].update_value(0, 30)
                        if "Air Speed" in self.metrics:
                            self.metrics["Air Speed"].update_value(0, 150)
                    except Exception as e:
                        print(f"Zero metrics update error: {e}")
            
            # Update HUD widget regardless of connection state
            if hasattr(self, 'right_hud') and self.right_hud:
                try:
                    # print(hud_data)
                    self.right_hud.update_hud(hud_data)
                except Exception as e:
                    print(f"HUD Update Error: {e}")
            
            # Add section to update the gauges on the map
            if hasattr(self, 'map_widget') and hasattr(self.map_widget, 'update_gauges_data'):
                try:
                    self.map_widget.update_gauges_data(hud_data)
                except Exception as e:
                    print(f"Map Gauge Update Error: {e}")
            
            # Run any additional UI update connections
            if hasattr(self, 'ui_update_connections'):
                for update_func in self.ui_update_connections:
                    try:
                        update_func()
                    except Exception as e:
                        print(f"UI Update Connection Error: {e}")
        
        except Exception as e:
            print(f"General Update UI Error: {e}")

    def get_distance_metres(self, location1, location2):
        try:
            from math import sin, cos, sqrt, atan2, radians
            
            if not location1 or not location2:
                return 0
                
            try:
                lat1 = radians(location1.lat)
                lon1 = radians(location1.lon)
                lat2 = radians(location2.lat)
                lon2 = radians(location2.lon)
            except AttributeError:
                print("Error accessing lat/lon attributes")
                return 0
            
            R = 6371.0
            
            dlon = lon2 - lon1
            dlat = lat2 - lat1
            
            a = sin(dlat / 2)**2 + cos(lat1) * cos(lat2) * sin(dlon / 2)**2
            c = 2 * atan2(sqrt(a), sqrt(1 - a))
            
            distance = R * c * 1000
            
            return distance
        except Exception as e:
            print(f"Error calculating ground distance: {e}")
            return 0

    def get_distance_3d_metres(self, location1, location2):
        try:
            from math import sqrt
            
            ground_distance = self.get_distance_metres(location1, location2)
            
            alt1 = self.get_altitude(location1)
            alt2 = self.get_altitude(location2)
            
            alt_difference = abs(alt1 - alt2)
            
            distance_3d = sqrt(ground_distance**2 + alt_difference**2)
            
            return distance_3d
        except Exception as e:
            print(f"Error calculating 3D distance: {e}")
            return 0

    def calculate_dist_to_mav(self):
        try:
            if not self.current_location:
                if self.vehicle and self.vehicle.location and self.vehicle.location.global_relative_frame:
                    self.current_location = self.vehicle.location.global_relative_frame
                    print(f"Retrieved current location directly: {self.current_location}")
                else:
                    print("Cannot calculate dist to MAV: Current location is None")
                    return 0
                
            if not self.home_location:
                if self.vehicle and self.vehicle.home_location:
                    self.home_location = self.vehicle.home_location
                    print(f"Retrieved home location directly: {self.home_location}")
                else:
                    print("Cannot calculate dist to MAV: Home location is None")
                    return 0

            try:
                current_lat = self.current_location.lat
                current_lon = self.current_location.lon
                current_alt = self.get_altitude(self.current_location)
                
                home_lat = self.home_location.lat
                home_lon = self.home_location.lon
                home_alt = self.get_altitude(self.home_location)
                
                # print(f"Dist to MAV - Current: ({current_lat}, {current_lon}, {current_alt})")
                # print(f"Dist to MAV - Home: ({home_lat}, {home_lon}, {home_alt})")
            except Exception as e:
                print(f"Error accessing location attributes: {e}")
            
            # Calculate distance
            distance = self.get_distance_3d_metres(self.current_location, self.home_location)
            # print(f"Distance to MAV: {distance} meters")
            
            return int(distance)
        except Exception as e:
            print(f"Error in calculate_dist_to_mav: {e}")
            import traceback
            traceback.print_exc()
            return 0

    def calculate_dist_to_wp(self):
        try:
            if not self.current_location:
                if self.vehicle and self.vehicle.location and self.vehicle.location.global_relative_frame:
                    self.current_location = self.vehicle.location.global_relative_frame
                    print(f"Retrieved current location directly: {self.current_location}")
                else:
                    print("Cannot calculate dist to WP: Current location is None")
                    return 0
                
            if not self.waypoints:
                print("Cannot calculate dist to WP: No waypoints available")
                return 0
                
            if self.current_waypoint_index >= len(self.waypoints):
                print(f"Cannot calculate dist to WP: Invalid waypoint index {self.current_waypoint_index} >= {len(self.waypoints)}")
                if len(self.waypoints) > 0:
                    # Automatically adjust to last waypoint
                    self.current_waypoint_index = len(self.waypoints) - 1
                    print(f"Adjusted to waypoint index: {self.current_waypoint_index}")
                else:
                    return 0
                
            target_wp = self.waypoints[self.current_waypoint_index]
            target_location = target_wp['location']
            
            if not target_location:
                print("Cannot calculate dist to WP: Target location is None")
                return 0
            
            # Get coordinates for debug output
            try:
                current_lat = self.current_location.lat
                current_lon = self.current_location.lon
                current_alt = self.get_altitude(self.current_location)
                
                target_lat = target_location.lat
                target_lon = target_location.lon
                target_alt = self.get_altitude(target_location)
                
                # print(f"Dist to WP - Current: ({current_lat}, {current_lon}, {current_alt})")
                # print(f"Dist to WP - Target: ({target_lat}, {target_lon}, {target_alt})")
            except Exception as e:
                print(f"Error accessing location attributes: {e}")
            
            # Calculate distance
            distance = self.get_distance_3d_metres(self.current_location, target_location)
            # print(f"Distance to WP: {distance} meters")
            
            return int(distance)
        except Exception as e:
            print(f"Error in calculate_dist_to_wp: {e}")
            import traceback
            traceback.print_exc()
            return 0

    def get_altitude(self, location):
        if not location:
            print("Cannot get altitude from None location")
            return 0
            
        try:
            # Try direct alt attribute first (LocationGlobalRelative typically has this)
            if hasattr(location, 'alt'):
                return location.alt
                
            # For vehicle location, might need to access through global_relative_frame
            if hasattr(location, 'global_relative_frame') and location.global_relative_frame:
                return location.global_relative_frame.alt
                
            # For command waypoints, might be accessing z attribute
            if hasattr(location, 'z'):
                return location.z
                
            print("Could not find altitude attribute")
            return 0
        except Exception as e:
            print(f"Error getting altitude: {e}")
            return 0
    
    def run_diagnostics(self):
        """Run comprehensive diagnostics on vehicle connection and attributes"""
        print("\n=== RUNNING DRONE CONNECTION DIAGNOSTICS ===")
        
        # Check if vehicle exists
        if not hasattr(self, 'vehicle') or not self.vehicle:
            print("ERROR: Vehicle is not initialized")
            return
        
        print(f"Vehicle object exists: {self.vehicle}")
        
        # Check connection status
        try:
            # Attempt to get a basic attribute to verify connection
            version = self.vehicle.version
            print(f"✓ Connection active - Vehicle version: {version}")
        except Exception as e:
            print(f"✗ Connection appears broken: {e}")
            return
        
        # Check critical attributes
        attributes_to_check = [
            ("location", lambda v: v.location),
            ("global_relative_frame", lambda v: v.location.global_relative_frame if v.location else None),
            ("lat/lon", lambda v: (v.location.global_relative_frame.lat, v.location.global_relative_frame.lon) 
                                if v.location and v.location.global_relative_frame else None),
            ("groundspeed", lambda v: v.groundspeed),
            ("home_location", lambda v: v.home_location),
            ("attitude", lambda v: v.attitude),
            ("heading", lambda v: v.heading),
            ("commands", lambda v: v.commands),
            ("command count", lambda v: v.commands.count if v.commands else None),
        ]
        
        print("\n--- Vehicle Attributes ---")
        for name, getter in attributes_to_check:
            try:
                value = getter(self.vehicle)
                print(f"✓ {name}: {value}")
            except Exception as e:
                print(f"✗ Error accessing {name}: {e}")
        
        # Check our cached values
        print("\n--- Cached Values ---")
        cached_values = [
            ("self.current_location", lambda s: s.current_location),
            ("self.home_location", lambda s: s.home_location),
            ("self.waypoints", lambda s: f"{len(s.waypoints)} waypoints" if s.waypoints else None),
            ("self.current_waypoint_index", lambda s: s.current_waypoint_index),
        ]
        
        for name, getter in cached_values:
            try:
                value = getter(self)
                print(f"✓ {name}: {value}")
            except Exception as e:
                print(f"✗ Error accessing {name}: {e}")
        
        # Try calculating distances manually
        print("\n--- Distance Calculations ---")
        if self.current_location and self.home_location:
            try:
                ground_dist = self.get_distance_metres(self.current_location, self.home_location)
                print(f"✓ Ground distance to MAV: {ground_dist:.1f} meters")
            except Exception as e:
                print(f"✗ Error calculating ground distance: {e}")
                
            try:
                dist_3d = self.get_distance_3d_metres(self.current_location, self.home_location) 
                print(f"✓ 3D distance to MAV: {dist_3d:.1f} meters")
            except Exception as e:
                print(f"✗ Error calculating 3D distance: {e}")
        else:
            print("✗ Cannot calculate distances - missing location data")
        
        print("\n=== DIAGNOSTICS COMPLETE ===\n")
        
        # Return whether we have all critical data
        has_critical_data = (self.vehicle and 
                            self.current_location and 
                            self.home_location and 
                            len(self.waypoints) > 0)
        
        return has_critical_data

    def start_ui_updates(self):
        """Start periodic UI updates"""
        if not hasattr(self, 'ui_timer') or not self.ui_timer.isActive():
            self.ui_timer = QTimer()
            self.ui_timer.timeout.connect(self.update_ui)
            self.ui_timer.start(20)  # Update every 500 ms

    def stop_ui_updates(self):
        """Stop UI updates"""
        if hasattr(self, 'ui_timer') and self.ui_timer.isActive():
            self.ui_timer.stop()

    
    def create_flight_metrics(self, layout):
        metrics_frame = QFrame()
        metrics_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(15, 20, 35, 100);
                border-radius: 12px;
                border: 1px solid rgba(0, 204, 255, 60);
            }
        """)
        
        metrics_layout = QVBoxLayout(metrics_frame)
        metrics_layout.setContentsMargins(0, 0, 0, 0)
        metrics_layout.setSpacing(0)
        
        title_label = QLabel("FLIGHT METRICS")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            color: #00ccff;
            font-size: 12px;
            font-weight: bold;
            background-color: rgba(10, 15, 30, 120);
            border-radius: 4px;
            padding: 3px;
        """)
        metrics_layout.addWidget(title_label)
        
        # Create metrics with smaller progress bars
        self.metrics = {}
        metric_data = [
            ("Ground Speed", "m/s"),
            ("Altitude", "m"),
            ("Yaw", "deg"),
            ("Dist to WP", "m"),
            ("Dist to MAV", "m"),
            ("Vertical Speed", "m/s")
        ]
        
        for metric, unit in metric_data:
            metric_widget = MetricWidget(metric, unit)
            metric_widget.setFixedHeight(33)
            metrics_layout.addWidget(metric_widget)
            self.metrics[metric] = metric_widget
        
        metrics_layout.addStretch()
        layout.addWidget(metrics_frame)
    
    def update_speed_graph(self):
        """Update the speed graph with current airspeed data from VFR_HUD or metrics"""
        if not hasattr(self, 'speed_graph') or not self.speed_graph:
            return
            
        # Pass vehicle reference to speed graph if available
        if hasattr(self, 'vehicle') and self.vehicle:
            self.speed_graph.vehicle = self.vehicle
            
        # If we have VFR_HUD data, make it available to the speed graph
        if hasattr(self, 'vfr_hud_data') and self.vfr_hud_data:
            self.speed_graph.parent_vfr_hud_data = self.vfr_hud_data

    def create_speed_graph(self, layout):
        self.speed_graph = SpeedGraphWidget(self)
        layout.addWidget(self.speed_graph)
        
        # Connect the speed graph to the update_ui cycle
        if not hasattr(self, 'ui_update_connections'):
            self.ui_update_connections = []
        self.ui_update_connections.append(self.update_speed_graph)
    
    def create_action_dropdown(self, layout , x):
        action_frame = QFrame()
        action_frame.setStyleSheet("""
            QFrame {
                background-color: rgba(15, 20, 35, 100);
                border-radius: 8px;
                border: 1px solid rgba(0, 204, 255, 60); 
                padding: 5px;
            }
        """)
        
        action_layout = QVBoxLayout(action_frame )
        action_layout.setContentsMargins(10, 10, 10, 10)
        action_layout.setSpacing(8)

        title_label = QLabel("FLIGHT ACTIONS")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            color: #00ccff;
            font-size: 12px;
            font-weight: bold;
            background-color: rgba(10, 15, 30, 120);
            border-radius: 4px;
            padding: 3px;
        """)
        # action_layout.addWidget(title_label)

        action_label = QLabel("Select Action:")
        action_label.setStyleSheet("color: #7af7ff;")
        
        action_dropdown = FuturisticComboBox()
        action_dropdown.addItems(["Actions", "Messages", "Telemetry Logs", "Dataflash Logs", "Payload Control"])
        
        # action_layout.addWidget(action_label)
        action_layout.addWidget(action_dropdown)

        self.action_stack = QStackedWidget()
        self.action_stack.addWidget(DroneControlUI())
        self.action_stack.addWidget(x)
        self.action_stack.addWidget(LogPlaybackUI())
        self.action_stack.addWidget(FuturisticPanel())
        self.action_stack.addWidget(TiltPanRollUI())

        action_layout.addWidget(self.action_stack)

        def on_action_changed(index):
            self.action_stack.setCurrentIndex(index)
        
        action_dropdown.currentIndexChanged.connect(on_action_changed)

        layout.addWidget(action_frame)
        
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DataPageFF")
        self.setStyleSheet("background-color: #050a14;")
        self.resize(1200, 800)
        self.central_widget = DataPage()
        self.setCentralWidget(self.central_widget)
        
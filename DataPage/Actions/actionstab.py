import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QGridLayout, QPushButton, QComboBox, QSpinBox, QVBoxLayout, QSizePolicy)
from PyQt6.QtGui import QColor, QPalette, QFont, QFontMetrics

class DroneControlUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Drone Control Interface")
        
        # Define color palette variables for use throughout the UI
        self.colors = {
            "black": "#000000",
            "white": "#ffffff",
            "cyan": "#00ffff",
            "dark_gray": "#050505",
            "black_70": "rgba(0, 0, 0, 0.7)",
            "black_80": "rgba(0, 0, 0, 0.8)",
            "black_85": "rgba(0, 0, 0, 0.85)",
            "black_90": "rgba(0, 0, 0, 0.9)",
            "deep_navy": "rgba(0, 15, 30, 0.95)",
            "cyan_10": "rgba(0, 255, 255, 0.1)",
            "cyan_20": "rgba(0, 255, 255, 0.2)",
            "cyan_50": "rgba(0, 255, 255, 0.5)",
            "cyan_70": "rgba(0, 255, 255, 0.7)",
            "red": "#ff0842",
            "light_red": "#ff5555",
            "hot_pink": "#ff2e6d",
            "red_overlay": "rgba(255, 85, 85, 0.15)",
            "deep_blue": "#111184",
        }
        
        # Set the application dark background
        self.set_dark_theme()
        
        # Initialize variables for storing control values
        self.dropdown1_value = "Loiter_U"
        self.dropdown2_value = ""
        self.dropdown3_value = "Auto"
        self.dropdown4_value = "Retract"
        
        # Create the central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.grid_layout = QGridLayout(central_widget)
        self.grid_layout.setSpacing(10)  # Minimal spacing
        self.grid_layout.setContentsMargins(10, 10, 10, 10)  # Minimal margins
        
        # Create the UI components
        self.setup_ui()
    
    def set_dark_theme(self):
        """Set the dark theme for the application using the provided color palette"""
        dark_palette = QPalette()
        dark_palette.setColor(QPalette.ColorRole.Window, QColor(self.colors["dark_gray"]))
        dark_palette.setColor(QPalette.ColorRole.WindowText, QColor(self.colors["white"]))
        dark_palette.setColor(QPalette.ColorRole.Base, QColor(self.colors["black"]))
        dark_palette.setColor(QPalette.ColorRole.AlternateBase, QColor(self.colors["dark_gray"]))
        dark_palette.setColor(QPalette.ColorRole.Text, QColor(self.colors["white"]))
        dark_palette.setColor(QPalette.ColorRole.Button, QColor(self.colors["dark_gray"]))
        dark_palette.setColor(QPalette.ColorRole.ButtonText, QColor(self.colors["white"]))
        self.setPalette(dark_palette)
    
    def setup_ui(self):
        """Set up all UI components"""
        # Create the dropdowns in the leftmost column
        self.create_dropdowns()
        
        # Create all the buttons and number inputs
        self.create_buttons()
        
        # Configure row stretching
        for i in range(5):
            self.grid_layout.setRowStretch(i, 1)
    
    def create_dropdowns(self):
        """Create the dropdown menus in the leftmost column"""
        # Improved dropdown style with more compact appearance
        dropdown_style = f"""
            QComboBox {{
                background-color: {self.colors["black"]};
                color: {self.colors["cyan"]};
                border: 1px solid {self.colors["cyan"]};
                border-radius: 5px;
                padding: 2px;
                padding-left: 5px;
                padding-right: 10px;  /* Space for arrow */
                min-height: 20px;
                max-height: 30px;
                font-size: 8pt;
            }}
            QComboBox:hover {{
                background-color: {self.colors["cyan_20"]};
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: right;
                width: 15px;
                border-left: 1px solid {self.colors["cyan"]};
                border-top-right-radius: 5px;
                border-bottom-right-radius: 5px;
            }}
            QComboBox::down-arrow {{
                image: none;
                width: 0;
                height: 0;
                border: 3px solid transparent;
                border-top: 3px solid {self.colors["cyan"]};
                top: 3px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {self.colors["black"]};
                color: {self.colors["cyan"]};
                selection-background-color: {self.colors["cyan"]};
                selection-color: {self.colors["black"]};
                border: 1px solid {self.colors["cyan"]};
                font-size: 10pt;
            }}
        """
        
        # Items for each dropdown
        items = [
            # Dropdown 1
            ["Loiter_Unlim", "Return_To_Launch", "Preflight_Calibration", "Mission_Start", "Preflight_Reboot_Shutdown", "Trigger_Camera", "System_Time", "Battery_Reset", "ADSB_Out_Ident", "Scripting_cmd_stop_and_restart", "Scripting_cmd_stop", "HighLatency_Enable", "HighLatency_Disable", "Toggle_Safety_Switch", "Do_Parachute"],
            
            # Dropdown 2
            ["0 (HOME)", ""],
            
            # Dropdown 3
            ["Auto", "Manual", "Acro", "Steering", "Hold", "Loiter", "Follow", "Simple", "Dock", "Circle", "RTL", "SmartRTL", "Guided"],
            
            # Dropdown 4
            ["Retracted", "Neutral", "MavLink Targeting", "RC Targeting", "GPS Point"],
        ]
        
        # Functions to connect to each dropdown
        change_functions = [
            self.dropdown1_changed,
            self.dropdown2_changed,
            self.dropdown3_changed,
            self.dropdown4_changed
        ]
        
        # Create each dropdown
        for row in range(4):
            dropdown = QComboBox()
            dropdown.addItems(items[row])
            dropdown.setStyleSheet(dropdown_style)
            
            # Make dropdown adjustable in width - expand horizontally but limit vertically
            dropdown.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            dropdown.setMaximumHeight(30)
            dropdown.setMinimumHeight(20)
            
            # Use ellipsis for text that's too long
            dropdown.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            
            # Ensure dropdown has a reasonable width
            dropdown.setMinimumContentsLength(10)  # Show at least ~8 characters
            
            # Connect signal
            dropdown.currentTextChanged.connect(change_functions[row])
            
            # Add to layout
            self.grid_layout.addWidget(dropdown, row, 0)
    
    def create_buttons(self):
        # Define the button labels
        button_labels = [
            ["", "Do Action", "Auto", "Set Home Alt"],
            ["", "Set WP", "Loiter", "Restart Mission"],
            ["", "Set Mode", "RTL", "Raw Sensor\nView"],
            ["", "Set Mount", "Joystick", "Arm/Disarm"],
            ["Message", "Resume Mission", "Abort Landing", "Clear Track"]
        ]
        
        # buttons style
        button_style = f"""
            QPushButton {{
                background-color: {self.colors["black"]};
                color: {self.colors["cyan"]};
                border: 1px solid {self.colors["cyan_50"]};
                border-radius: 2px;
                padding: 2px;
                margin: 1px;
                font-weight: bold;
                font-size: 7pt;
                min-height: 20px;
                max-height: 30px;
            }}
            QPushButton:hover {{
                background-color: {self.colors["cyan"]};
                color: {self.colors["black"]};
                border: 1px solid {self.colors["cyan"]};
            }}
            QPushButton:pressed {{
                background-color: {self.colors["cyan_70"]};
                color: {self.colors["black"]};
            }}
        """

        # Create buttons for each position in the grid
        for row in range(5):
            for col in range(4):
                if button_labels[row][col]:
                    # Create a button for this position
                    button = QPushButton(button_labels[row][col])
                    button.setStyleSheet(button_style)
                    
                    # Make button adjustable in width
                    button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                    button.setMaximumHeight(30)
                    
                    # Set smart text handling for small buttons
                    button.setProperty("text-shrinking", True)
                    
                    button.clicked.connect(lambda checked, r=row, c=col: self.button_clicked(r, c))
                    self.grid_layout.addWidget(button, row, col)
    
    # Dropdown value change handlers
    def dropdown1_changed(self, text):
        self.dropdown1_value = text
        print(f"Dropdown 1 value changed to: {self.dropdown1_value}")
    
    def dropdown2_changed(self, text):
        self.dropdown2_value = text
        print(f"Dropdown 2 value changed to: {self.dropdown2_value}")
    
    def dropdown3_changed(self, text):
        self.dropdown3_value = text
        print(f"Dropdown 3 value changed to: {self.dropdown3_value}")
    
    def dropdown4_changed(self, text):
        self.dropdown4_value = text
        print(f"Dropdown 4 value changed to: {self.dropdown4_value}")

    # Button click handlers
    def button_clicked(self, row, col):
        button_positions = {
            (0, 1): "Do Action",
            (0, 2): "Auto",
            (0, 3): "Set Home Alt",
            (1, 1): "Set WP",
            (1, 2): "Loiter",
            (1, 3): "Restart Mission",
            (2, 1): "Set Mode",
            (2, 2): "RTL",
            (2, 3): "Raw Sensor View",
            (3, 1): "Set Mount",
            (3, 2): "Joystick",
            (3, 3): "Arm/ Disarm",
            (4, 0): "Message",
            (4, 1): "Resume Mission",
            (4, 2): "Abort Landing",
            (4, 3): "Clear Track"
        }
        button_name = button_positions.get((row, col), f"Button at {row}, {col}")
        print(f"Clicked: {button_name}")

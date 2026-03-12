from PyQt6.QtWidgets import (QHBoxLayout, QVBoxLayout, QFrame, QLabel, 
                            QComboBox, QLineEdit, QCheckBox, QPushButton, 
                            QListWidget, QListWidgetItem, QSizePolicy)
from PyQt6.QtGui import QFont, QColor
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QRect
from datetime import datetime

# Severity levels for messages
SEVERITY = {
    1: ("EMERGENCY", "#ff0000"),
    2: ("ALERT",     "#ff4000"),
    3: ("CRITICAL",  "#ff8000"),
    4: ("ERROR",     "#ffbf00"),
    5: ("WARNING",   "#ffff00"),
    6: ("NOTICE",    "#80ff00"),
    7: ("INFO",      "#00ffff"),
    8: ("DEBUG",     "#808080"),
}

class MessageViewer(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("messageViewer")
        
        # Minimal styling
        self.setStyleSheet("""
            #messageViewer {
                background-color: rgba(5, 15, 35, 0.4);
                border : none;
            }
        """)
        
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(5)

        # Controls row
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(5)

        # Severity filter
        self.filter_combo = QComboBox()
        self.filter_combo.addItem("ALL", None)
        for sev, (label, color) in SEVERITY.items():
            # Color the severity options in the dropdown
            self.filter_combo.addItem(label, sev)
            idx = self.filter_combo.count() - 1
            self.filter_combo.setItemData(idx, QColor(color), Qt.ItemDataRole.ForegroundRole)
        self.filter_combo.setStyleSheet("color: white; background-color: rgba(10, 20, 40, 0.7);")
        ctrl_row.addWidget(self.filter_combo)

        # Search input
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search")
        self.search_edit.setStyleSheet("color: white; background-color: rgba(10, 20, 40, 0.7);")
        ctrl_row.addWidget(self.search_edit)

        # Auto-scroll checkbox
        self.auto_scroll = QCheckBox("Auto-scroll")
        self.auto_scroll.setChecked(True)
        self.auto_scroll.setStyleSheet("color: white;")
        ctrl_row.addWidget(self.auto_scroll)

        # Clear button
        clear_btn = QPushButton("Clear")
        clear_btn.setStyleSheet("color: white; background-color: rgba(30, 40, 60, 0.7);")
        clear_btn.clicked.connect(self._clear)
        ctrl_row.addWidget(clear_btn)
        
        main_layout.addLayout(ctrl_row)

        # Message list
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("""
            QListWidget {
                background-color: rgba(0, 0, 0, 0.5); 
                border : none;
                color: white;
            }
            QListWidget::item {
                border: 1px solid rgba(255, 255, 255, 0.2);
                margin: 0px;
                padding: 2px;
            }
        """)
        self.list_widget.setWordWrap(True)
        self.list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        main_layout.addWidget(self.list_widget)

        # Track active animations
        self.animations = []

        # Internal storage of messages
        self._messages = []

        # Connect UI signals
        self.filter_combo.currentIndexChanged.connect(self._refresh_view)
        self.search_edit.textChanged.connect(self._refresh_view)

    def add_new_msg(self, text, severity=6):
        """Add a new message to the viewer."""
        print('message add request received')
        timestamp = datetime.now()
        
        # Store the message
        self._messages.insert(0, (severity, text, timestamp))
        
        # If passes filter, add to view
        if self._passes_filter(severity, text):
            self._add_item_widget(severity, text, timestamp, animate=True)
        
        # Trim message list if it gets too long
        if len(self._messages) > 500:
            self._messages = self._messages[:500]

    def _passes_filter(self, severity, text):
        """Check if message passes current filter."""
        sev_filter = self.filter_combo.currentData()
        if sev_filter is not None and severity != sev_filter:
            return False
        term = self.search_edit.text().lower().strip()
        if term and term not in text.lower():
            return False
        return True

    def _add_item_widget(self, severity, text, timestamp, animate=False):
        """Create a QListWidgetItem with colored segments."""
        label, color = SEVERITY.get(severity, ("UNKNOWN", "#ffffff"))
        ts_str = timestamp.strftime("%H:%M:%S")

        full_text = f"[{ts_str}] [{label}] {text}"
        
        item = QListWidgetItem(full_text)
        item.setTextAlignment(Qt.AlignmentFlag.AlignLeft)
        
        # Set the text color according to severity
        item.setForeground(QColor(color))
        
        font = QFont("Monospace", 8)
        item.setFont(font)

        self.list_widget.insertItem(0, item)

        if animate:
            # Apply RTL slide animation
            self._animate_rtl_slide(item)

        if self.auto_scroll.isChecked():
            self.list_widget.setCurrentRow(0)
            self.list_widget.scrollToItem(item, QListWidget.ScrollHint.PositionAtTop)
    
    def _animate_rtl_slide(self, item):
        """Apply right-to-left slide animation to the given item."""
        # Get the item widget
        item_widget = self.list_widget.itemWidget(item)
        # If no item widget exists, create one
        if not item_widget:
            # Get the item rect
            rect = self.list_widget.visualItemRect(item)
            
            # Create the animation
            anim = QPropertyAnimation(self.list_widget.viewport(), b"geometry")
            anim.setDuration(300)  # 300ms duration
            
            # Get viewport geometry
            viewport = self.list_widget.viewport()
            start_rect = viewport.geometry()
            
            # Starting position (shifted right)
            start_rect.setLeft(-rect.width())
            start_rect.setRight(viewport.width())
            
            # Final position
            end_rect = viewport.geometry()
            
            # Set animation values
            anim.setStartValue(start_rect)
            anim.setEndValue(end_rect)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            
            # Start animation
            anim.start()
            
            # Keep reference to prevent garbage collection
            self.animations.append(anim)
    
    def _refresh_view(self):
        """Rebuild the visible list based on current filters."""
        self.list_widget.clear()
        for severity, text, timestamp in self._messages:
            if self._passes_filter(severity, text):
                # Don't animate during refresh
                self._add_item_widget(severity, text, timestamp, animate=False)

    def _clear(self):
        """Clear both stored messages and UI."""
        self._messages.clear()
        self.list_widget.clear()

    def update_status(self, status_text, is_error=False):
        """Update the status label with given text."""
        color = "#ff0000" if is_error else "#ffff00"
        self.status_label.setText(status_text)
        self.status_label.setStyleSheet(f"color: {color}; font-weight: bold;")
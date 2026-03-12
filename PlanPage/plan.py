import json
from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QFileDialog, QMessageBox
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

class WaypointBridge(QObject):
    waypointAdded = pyqtSignal(float, float)
    waypointsCleared = pyqtSignal()
    waypointsLoaded = pyqtSignal(str)
    missionWritten = pyqtSignal(bool, str)

    @pyqtSlot(float, float)
    def addWaypoint(self, lat, lng):
        #print(f"New Waypoint: {lat}, {lng}")
        self.waypointAdded.emit(lat, lng)
        
    @pyqtSlot()
    def clearWaypoints(self):
        #print("Clearing all waypoints")
        self.waypointsCleared.emit()
        
        # In your Python bridge class

    @pyqtSlot(str)
    def saveWaypointsWithDialog(self, json_string):
        # Show file save dialog with .waypoints file filter
        file_name, _ = QFileDialog.getSaveFileName(
            None,
            "Save Waypoints",
            "",
            "Waypoints Files (*.waypoints);;All Files (*)"
        )

        if file_name:
            if not file_name.endswith('.waypoints'):
                file_name += '.waypoints'

            try:
                data = json.loads(json_string)

                # Start constructing the .waypoints content
                lines = ["QGC WPL 110"]
                
                # Process home position (index 0)
                home_lat, home_lng = data["home"]
                # Format: INDEX CURRENT FRAME COMMAND PARAM1 PARAM2 PARAM3 PARAM4 LAT LON ALT AUTOCONTINUE
                lines.append(f"0\t1\t0\t16\t0\t0\t0\t0\t{home_lat}\t{home_lng}\t0\t1")
                
                # Process regular waypoints
                for i, wp in enumerate(data["waypoints"], start=1):
                    # Map command types to MAVLink command numbers
                    cmd_type = wp.get('command', 'Waypoint')
                    cmd_id = 16  # Default: Waypoint (MAV_CMD_NAV_WAYPOINT)
                    p1, p2, p3, p4 = 0, 0, 0, 0  # Default params
                    
                    # Map UI command names to MAVLink command IDs and set appropriate params
                    if cmd_type == "Waypoint":
                        cmd_id = 16  # MAV_CMD_NAV_WAYPOINT
                    elif cmd_type == "Landing":
                        cmd_id = 21  # MAV_CMD_NAV_LAND
                    elif cmd_type == "Takeoff":
                        cmd_id = 22  # MAV_CMD_NAV_TAKEOFF
                        p1 = 15.0  # Default pitch (degrees)
                    elif cmd_type == "RTL":
                        cmd_id = 20  # MAV_CMD_NAV_RETURN_TO_LAUNCH
                    elif cmd_type == "Loiter":
                        cmd_id = 17  # MAV_CMD_NAV_LOITER_UNLIM
                        p3 = 1.0  # Clockwise loiter by default
                    
                    # Format: INDEX CURRENT FRAME COMMAND PARAM1 PARAM2 PARAM3 PARAM4 LAT LON ALT AUTOCONTINUE
                    # FRAME: 3 for relative alt (more common in waypoint files)
                    frame = 3
                    current = 0  # Not current waypoint
                    
                    # Set autocontinue to 0 for landing commands (typically the end of a mission)
                    # and 1 for all other commands
                    autocontinue = 0 if cmd_type == "Landing" else 1
                    
                    # Use altitude from the waypoint or default to 0
                    alt = wp.get('alt', 0)
                    
                    lines.append(
                        f"{i}\t{current}\t{frame}\t{cmd_id}\t{p1}\t{p2}\t{p3}\t{p4}\t{wp['lat']}\t{wp['lng']}\t{alt}\t{autocontinue}"
                    )

                with open(file_name, 'w') as f:
                    f.write("\n".join(lines))

                QMessageBox.information(None, "Success", f"Waypoints saved to {file_name}")
            except Exception as e:
                QMessageBox.critical(None, "Error", f"Failed to save waypoints: {str(e)}")
    
        
    @pyqtSlot()
    def loadWaypointsWithDialog(self):
        file_name, _ = QFileDialog.getOpenFileName(
            None,
            "Load Waypoints",
            "",
            "Waypoints Files (*.waypoints);;All Files (*)"
        )

        if file_name:
            try:
                with open(file_name, 'r') as f:
                    lines = f.readlines()
                
                if not lines or not lines[0].strip().startswith("QGC WPL"):
                    raise ValueError("Invalid waypoints file format")
                
                # Parse waypoints file
                waypoints_data = {"home": None, "waypoints": []}
                
                for i, line in enumerate(lines):
                    if i == 0:  # Skip header line
                        continue
                        
                    parts = line.strip().split("\t")
                    if len(parts) < 12:  # Need at least the basic fields
                        continue
                        
                    index = int(parts[0])
                    current = int(parts[1])
                    frame = int(parts[2])
                    cmd_id = int(parts[3])
                    p1 = float(parts[4])
                    p2 = float(parts[5])
                    p3 = float(parts[6])
                    p4 = float(parts[7])
                    lat = float(parts[8])
                    lng = float(parts[9])
                    alt = float(parts[10])
                    autocontinue = int(parts[11]) if len(parts) > 11 else 1
                    
                    # Map MAVLink command IDs back to UI command names
                    cmd_type = "Waypoint"  # Default
                    if cmd_id == 16:
                        cmd_type = "Waypoint"
                    elif cmd_id == 21:
                        cmd_type = "Landing"
                        # Landing commands should have autocontinue=0
                        autocontinue = 0
                    elif cmd_id == 22:
                        cmd_type = "Takeoff"  
                    elif cmd_id == 20:
                        cmd_type = "RTL"
                    elif cmd_id == 17 or cmd_id == 18 or cmd_id == 19:
                        cmd_type = "Loiter"
                    
                    # First waypoint (index 0) is home position
                    if index == 0:
                        waypoints_data["home"] = [lat, lng]
                    else:
                        waypoint = {
                            "index": index,
                            "lat": lat,
                            "lng": lng,
                            "alt": alt,
                            "command": cmd_type
                        }
                        waypoints_data["waypoints"].append(waypoint)
                
                # Convert data to JSON and send to JavaScript
                waypoints_json = json.dumps(waypoints_data)
                self.waypointsLoaded.emit(waypoints_json)
                QMessageBox.information(None, "Success", f"Waypoints loaded from {file_name}")
                
            except Exception as e:
                QMessageBox.critical(None, "Error", f"Failed to load waypoints: {str(e)}")
                

    def set_data_page(self, data_page):
        self.data_page = data_page
        
    
    @pyqtSlot(str, result=str)
    def writeMission(self, waypoints_json):
        # try:
        #     # Parse the JSON string to get waypoints
        #     waypoints_data = json.loads(waypoints_json)
            
        #     # Debug: Print what we received to understand the structure
        #     print(f"Received waypoints data: {waypoints_data}")
            
        #     # Format waypoints for sending to vehicle
        #     formatted_waypoints = []
            
        #     # Check if we received a list or dictionary
        #     if isinstance(waypoints_data, list):
        #         # Handle list of waypoints
        #         for point in waypoints_data:
        #             if isinstance(point, dict):
        #                 # Dictionary format
        #                 formatted_waypoint = {}
        #                 if 'lat' in point:
        #                     formatted_waypoint['lat'] = point['lat']
        #                 if 'lng' in point:
        #                     formatted_waypoint['lng'] = point['lng']
        #                 if 'alt' in point:
        #                     formatted_waypoint['alt'] = point['alt']
        #                 formatted_waypoints.append(formatted_waypoint)
        #             elif isinstance(point, list):
        #                 # List format - assuming [lat, lng, alt(optional)]
        #                 formatted_waypoint = {}
        #                 if len(point) >= 2:
        #                     formatted_waypoint['lat'] = point[0]
        #                     formatted_waypoint['lng'] = point[1]
        #                 if len(point) >= 3:
        #                     formatted_waypoint['alt'] = point[2]
        #                 formatted_waypoints.append(formatted_waypoint)
        #     elif isinstance(waypoints_data, dict):
        #         # Handle a single waypoint as dictionary
        #         formatted_waypoint = {}
        #         if 'lat' in waypoints_data:
        #             formatted_waypoint['lat'] = waypoints_data['lat']
        #         if 'lng' in waypoints_data:
        #             formatted_waypoint['lng'] = waypoints_data['lng']
        #         if 'alt' in waypoints_data:
        #             formatted_waypoint['alt'] = waypoints_data['alt']
        #         formatted_waypoints.append(formatted_waypoint)
            
        #     # Debug: Print the formatted waypoints
        #     print(f"Formatted waypoints: {formatted_waypoints}")
            
        #     # Pass the waypoints to the DataPage class
        #     if hasattr(self, 'data_page'):
        #         self.data_page.update_waypoints_in_data_page(formatted_waypoints)
        #         msg = "Mission waypoints sent to vehicle"
        #     else:
        #         # Find DataPage instance if it's not directly accessible
        #         from DataPage.data import DataPage
        #         data_pages = [w for w in QApplication.allWidgets() if isinstance(w, DataPage)]
        #         if data_pages:
        #             data_pages[0].update_waypoints_in_data_page(formatted_waypoints)
        #             msg = "Mission waypoints sent to vehicle"
        #         else:
        #             msg = "No DataPage instance found to send waypoints to"
            
        #     QMessageBox.information(None, "Success", msg)
        #     return msg
        # except Exception as e:
        #     error_msg = f"Failed to write mission: {str(e)}"
        #     print(error_msg)
        #     import traceback
        #     traceback.print_exc()  # Print the full stack trace   
        #     QMessageBox.critical(None, "Error", error_msg) # Show error message
        #     return error_msg # Return error message for JavaScript
        pass
    
    def _update_data_py_file(self, waypoints):
        try:
            # Read the existing content from data.py
            with open('data.py', 'r') as f:
                content = f.readlines()
            
            # Look for existing waypoints definition
            waypoints_start = -1
            waypoints_end = -1 
            
            for i, line in enumerate(content):
                if line.strip().startswith('waypoints = ['):
                    waypoints_start = i
                elif waypoints_start >= 0 and line.strip() == ']':
                    waypoints_end = i
                    break
            
            # Format the new waypoints
            waypoints_str = ['waypoints = [\n']
            for wp in waypoints:
                # Format each waypoint as a dictionary
                wp_str = f"    {wp},\n"
                waypoints_str.append(wp_str)
            waypoints_str.append(']\n')
            
            # If waypoints section exists, replace it
            if waypoints_start >= 0 and waypoints_end >= 0:
                content[waypoints_start:waypoints_end+1] = waypoints_str
            else:
                # Otherwise, append to the end of the file
                content.append('\n# Mission waypoints\n')
                content.extend(waypoints_str)
            
            # Write the modified content back to data.py
            with open('data.py', 'w') as f:
                f.writelines(content)
                
        except Exception as e:
            raise Exception(f"Error updating data.py: {str(e)}")
        
class PlanPage(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mission Planner Plan Page")
        self.resize(1520, 780)
        
        self.bridge = WaypointBridge()
        self.bridge.waypointAdded.connect(self.handle_new_waypoint)
        self.bridge.waypointsCleared.connect(self.handle_clear_waypoints)
        self.bridge.waypointsLoaded.connect(self.handle_load_waypoints)

        
        # Create the web view
        self.view = QWebEngineView()
        
        # Set up layout
        layout = QVBoxLayout()
        layout.addWidget(self.view)
        layout.setContentsMargins(0, 0, 0, 0)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.waypoints = []
        
        # Initialize web channel for JS-Python communication
        self.channel = QWebChannel()
        self.channel.registerObject("bridge", self.bridge)
        self.view.page().setWebChannel(self.channel)
        
        # Initialize the map content
        self.init_map()


    def init_map(self):
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8"/>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Futuristic Waypoint Navigator</title>
            <link rel="stylesheet" href="https://unpkg.com/leaflet/dist/leaflet.css" />
            <script src="https://unpkg.com/leaflet/dist/leaflet.js"></script>
            <script src="qrc:///qtwebchannel/qwebchannel.js"></script>
            
            <style>
                @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700&family=Rajdhani:wght@300;400;500&display=swap');
                @import url('https://fonts.googleapis.com/css2?family=Kanit:ital,wght@0,100;0,200;0,300;0,400;0,500;0,600;0,700;0,800;0,900;1,100;1,200;1,300;1,400;1,500;1,600;1,700;1,800;1,900&display=swap');
                @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@100..900&display=swap');
                @import url('https://fonts.googleapis.com/css2?family=Lexend+Deca:wght@100..900&display=swap');
                
                html, body, #map {
                    height: 100%;
                    margin: 0;
                    padding: 0;
                    background-color: #050505;
                    color: #00ffff;
                    font-family: 'Kanit', sans-serif;
                }
                                
                .leaflet-control-attribution {
                    background: rgba(0, 0, 0, 0.7) !important;
                    color: #00ffff !important;
                    font-family: 'lexend-deca', sans-serif;
                    border-radius: 4px;
                    border: 1px solid #00ffff;
                }
                
                .leaflet-control-attribution a {
                    color: #00ffff !important;
                }

                .leaflet-top.leaflet-left {
                    display: flex;
                    flex-direction: column;
                    align-items: flex-start;
                    margin: 10px;
                }
                
                #hoverBox {
                    background-color: rgba(0, 0, 0, 0.8);
                    border: 1px solid #00ffff;
                    border-radius: 6px;
                    box-shadow: 0 0 15px rgba(0, 255, 255, 0.5);
                    padding: 8px 15px;
                    font-family: 'lexend-deca', sans-serif;
                    font-size: 14px;
                    color: #00ffff;
                    margin-left: 50px;
                    margin-top: 10px;
                    backdrop-filter: blur(5px);
                }
                
                /* Home Navigation Box */
                #homeNavBox {
                    position: absolute;
                    top: 10px;
                    right: 10px;
                    z-index: 1000;
                    background-color: rgba(0, 0, 0, 0.8);
                    border: 1px solid #00ffff;
                    border-radius: 6px;
                    box-shadow: 0 0 15px rgba(0, 255, 255, 0.5);
                    padding: 10px;
                    display: flex;
                    align-items: center;
                    backdrop-filter: blur(5px);
                }
                
                #homeInputs {
                    display: flex;
                    flex-direction: column;
                    margin-right: 10px;
                }
                
                .homeInput {
                    padding: 3px;  /* Reduced from 5px */
                    margin: 2px 0; /* Reduced from 3px */
                    background-color: rgba(0, 0, 0, 0.7);
                    border: 1px solid #00ffff;
                    border-radius: 4px;
                    color: #00ffff;
                    font-family: 'lexend-deca', sans-serif;
                    font-size: 11px;  /* Reduced from 12px */
                    width: 120px;
                    height: 18px;    /* Added explicit height */
                    outline: none;
                }
                
                .homeInput::placeholder {
                    color: rgba(0, 255, 255, 0.5);
                }
                
                .homeInput:focus {
                    box-shadow: 0 0 10px rgba(0, 255, 255, 0.7);
                }
                
                #homeBtn {
                    width: 40px;
                    height: 40px;
                    border-radius: 50%;
                    background-color: rgba(0, 0, 0, 0.9);
                    color: #00ffff;
                    border: 2px solid #00ffff;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-family: 'Orbitron', sans-serif;
                    font-size: 18px;
                    font-weight: bold;
                    cursor: pointer;
                    box-shadow: 0 0 10px rgba(0, 255, 255, 0.5);
                    transition: all 0.3s ease;
                }
                
                #homeBtn:hover {
                    background-color: rgba(0, 255, 255, 0.2);
                    box-shadow: 0 0 15px rgba(0, 255, 255, 0.7);
                }
                
                #clearBtnContainer {
                    position: absolute;
                    top: 565px;
                    right: 10px;
                    z-index: 1000;
                    display: none;
                }
                
                #addWPContainer {
                    position: absolute;
                    top: 530px;
                    right: 10px;
                    z-index: 1000;
                    display: block;
                }
                
                #clearBtn {
                    background-color: rgba(0, 0, 0, 0.9);
                    color: #00ffff;
                    width: 200px;
                    border: 1px solid #00ffff;
                    border-radius: 12px;
                    padding: 8px 18px;
                    cursor: pointer;
                    font-family: 'outfit', sans-serif;
                    font-size: 12px;
                    font-weight: bold;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                    box-shadow: 0 0 15px rgba(0, 255, 255, 0.5);
                    transition: all 0.3s ease;
                    backdrop-filter: blur(5px);
                }
                
                #addWPBtn{
                    background-color: rgba(0, 0, 0, 0.9);
                    color: #00ffff;
                    width: 200px;
                    border: 1px solid #00ffff;
                    border-radius: 12px;
                    padding: 8px 18px;
                    cursor: pointer;
                    font-family: 'Outfit', sans-serif;
                    font-size: 12px;
                    font-weight: bold;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                    box-shadow: 0 0 15px rgba(0, 255, 255, 0.5);
                    transition: all 0.3s ease;
                    backdrop-filter: blur(5px);
                }
                
                #clearBtn:hover, #addWPBtn:hover {
                    box-shadow: 0 0 20px rgba(0, 255, 255, 0.8);
                }
                
                #tableContainer {
                    display: none;
                    position: absolute;
                    bottom: 10px;
                    transform: translateX(-50%);
                    max-height: 160px;
                    left: 50%;
                    width: 90%;
                    background-color: rgba(0, 0, 0, 0.9);
                    backdrop-filter: blur(10px);
                    z-index: 1000;
                    overflow-y: auto;
                    border-radius: 12px;
                    border: 1px solid #00ffff;
                    box-shadow: 0 0 20px rgba(0, 255, 255, 0.5);
                    font-family: 'lexend-deca', sans-serif;
                    font-size: 12px;
                    animation: fadeIn 0.5s ease-in-out;
                }
                
                table th:nth-child(1), /* S.NO column */
                table td:nth-child(1) {
                    width: 40px; /* Reduced width for S.NO column */
                }

                table th:nth-child(2), /* COMMAND column */
                table td:nth-child(2) {
                    width: 260px; /* Increased width for COMMAND column */
                }
                
                @keyframes fadeIn {
                    from { opacity: 0; transform: translateY(10px) translateX(-50%); }
                    to { opacity: 1; transform: translateY(0) translateX(-50%); }
                }
                
                @keyframes pulseGlow {
                    0% { box-shadow: 0 0 5px rgba(0, 255, 255, 0.4); }
                    50% { box-shadow: 0 0 15px rgba(0, 255, 255, 0.7); }
                    100% { box-shadow: 0 0 5px rgba(0, 255, 255, 0.4); }
                }
                
                table {
                    width: 100%;
                    border-collapse: separate;
                    border-spacing: 0;
                }
                
                th, td {
                    border: 1px solid #00ffff;
                    padding: 8px 12px;
                    text-align: center;
                    color: #00ffff;
                }
                
                th {
                    background-color: rgba(0, 15, 30, 0.95);
                    position: sticky;
                    top: 0;
                    font-family: 'lexend-deca', sans-serif;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                    color: #00ffff;
                    z-index: 10;
                    border-bottom: 2px solid rgba(0, 255, 255, 0.5);  /* Add a subtle border at the bottom */
                }
                
                tr:nth-child(even) {
                    background-color: rgba(0, 255, 255, 0.1);
                }
                
                /* Home waypoint row highlighting */
                tr.home-waypoint-row {
                    background-color: rgba(255, 85, 85, 0.15);
                }
                
                /* Custom marker styles */
                .waypoint-marker {
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    width: 24px;
                    height: 24px;
                    background-color: #111184;
                    border-radius: 50%;
                    box-shadow: 0 0 8px #00ffff, 0 0 16px #00ffff;
                    color: #00ffff;
                    font-family: 'Orbitron', sans-serif;
                    font-size: 12px;
                    font-weight: bold;
                    border: 2px solid #00ffff;
                    animation: pulse 2s infinite;
                }
                
                .home-marker {
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    width: 30px;
                    height: 30px;
                    background-color: #ff0842; /* More vibrant cyberpunk red */
                    border-radius: 50%;
                    box-shadow: 0 0 12px #ff2e6d, 0 0 20px #ff2e6d;
                    color: #ffffff;
                    font-family: 'Orbitron', sans-serif;
                    font-size: 14px;
                    font-weight: bold;
                    border: 2px solid #ff5555;
                    animation: pulseHome 2s infinite;
                }  
                
                @keyframes pulseHome {
                    0% {
                        transform: scale(0.95);
                        opacity: 1;
                    }
                    70% {
                        transform: scale(1.05);
                        opacity: 0.9;
                    }
                    100% {
                        transform: scale(0.95);
                        opacity: 1;
                    }
                }
                
                /* Custom scrollbar */
                ::-webkit-scrollbar {
                    width: 8px;
                }
                
                ::-webkit-scrollbar-track {
                    background: rgba(0, 255, 255, 0.1);
                    border-radius: 10px;
                }
                
                ::-webkit-scrollbar-thumb {
                    background: rgba(0, 255, 255, 0.5);
                    border-radius: 10px;
                }
                
                ::-webkit-scrollbar-thumb:hover {
                    background: #00ffff;
                }
                
                /* Styles for Leaflet controls */
                .leaflet-bar a {
                    background-color: rgba(0, 0, 0, 0.9);
                    color: #00ffff;
                    border: 1px solid #00ffff;
                }
                
                .leaflet-bar a:hover {
                    background-color: rgba(0, 255, 255, 0.9);
                }
                
                .leaflet-control-zoom {
                    border: none;
                    border-radius: 12px;
                }
                
                /* Save/Load buttons container */
                #saveLoadContainer {
                    position: absolute;
                    background-color: rgba(0, 0, 0, 0.85);
                    width: 178px;
                    padding: 10px;
                    top: 95px;
                    right: 10px;
                    z-index: 1000;
                    display: flex;
                    justify-content: space-evenly;
                    box-shadow: 0 0 10px rgba(0, 255, 255, 0.5);
                    border: 1px solid #00ffff;
                    border-radius: 12px;
                }
                
                #writeMissionContainer {
                    position: absolute;
                    background-color: rgba(0, 0, 0, 0.85);
                    width: 178px;
                    padding: 10px;
                    top: 150px;
                    right: 10px;
                    z-index: 1000;
                    display: flex;
                    justify-content: space-evenly;
                    box-shadow: 0 0 10px rgba(0, 255, 255, 0.5);
                    border: 1px solid #00ffff;
                    border-radius: 12px;
                }
                
                #planAttributeContainer {
                    position: absolute;
                    background-color: rgba(0, 0, 0, 0.85);
                    width: 178px;
                    padding: 10px;
                    top: 205px;
                    right: 10px;
                    z-index: 1000;
                    display: flex;
                    flex-direction: column;
                    box-shadow: 0 0 10px rgba(0, 255, 255, 0.5);
                    border: 1px solid #00ffff;  
                    border-radius: 12px;
                    align-items: center;
                }
                
                #planLabels {
                    font-family: 'lexend-deca', sans-serif;
                    font-size: 10px;
                }
                
                #wpRadiusInput, #loiterInput, #defaultAltInput, #altWrngInput{
                    width: 170px;
                }
                

                #saveBtn, #loadBtn, #writeMissionBtn {
                    background-color: rgba(0, 0, 0, 0.9);
                    color: #00ffff;
                    border: 1px solid #00ffff;
                    border-radius: 10px;
                    padding: 6px 12px;
                    cursor: pointer;
                    font-family: 'Outfit', sans-serif;
                    font-size: 12px;
                    font-weight: bold;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                    box-shadow: 0 0 10px rgba(0, 255, 255, 0.5);
                    transition: all 0.3s ease;
                    backdrop-filter: blur(5px);
                }
                
                #verifyHeightBtn, #mavftpBtn{
                    background-color: rgba(0, 0, 0, 0.9);
                    color: #00ffff;
                    border: 1px solid #00ffff;
                    border-radius: 10px;
                    padding: 6px 12px;
                    width: 160px;
                    cursor: pointer;
                    font-family: 'Outfit', sans-serif;
                    font-size: 12px;
                    font-weight: bold;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                    box-shadow: 0 0 10px rgba(0, 255, 255, 0.5);
                    transition: all 0.3s ease;
                    backdrop-filter: blur(5px);
                }
                
                #verifyHeightBtn{
                    margin: 10px 10px 5px 10px;
                }
                
                #mavftpBtn{
                    margin: 5px 10px 10px 10px;
                }

                #saveBtn:hover, #loadBtn:hover, #writeMissionBtn:hover, #verifyHeightBtn:hover, #mavftpBtn:hover {
                    background-color: rgba(0, 255, 255, 0.2);
                    box-shadow: 0 0 15px rgba(0, 255, 255, 0.8);
                }
                
                .command-dropdown {
                    background-color: rgba(0, 15, 30, 0.9);
                    color: #00ffff;
                    border: 1px solid #00ffff;
                    border-radius: 4px;
                    padding: 3px 8px;
                    font-family: 'Outfit', sans-serif;
                    width: 100%;
                    outline: none;
                    box-shadow: 0 0 8px rgba(0, 255, 255, 0.5);
                    appearance: none;
                    -webkit-appearance: none;
                    -moz-appearance: none;
                    cursor: pointer;
                    text-transform: uppercase;
                    font-size: 10px;
                    letter-spacing: 1px;
                    transition: all 0.3s ease;
                    background-image: linear-gradient(rgba(0, 255, 255, 0.1), rgba(0, 0, 0, 0.1)), 
                                    url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='12' height='6'><polygon points='0,0 12,0 6,6' fill='%2300ffff'/></svg>");
                    background-repeat: no-repeat;
                    background-position: right 10px center;
                    background-size: auto 40%, 10px;
                    padding-right: 30px;
                    line-height: 1.3; /* Base line height for the select element */
                }

                .command-dropdown:hover, .command-dropdown:focus {
                    background-color: rgba(0, 255, 255, 0.2);
                    box-shadow: 0 0 12px rgba(0, 255, 255, 0.7), inset 0 0 5px rgba(0, 255, 255, 0.3);
                    border-color: #00ffff;
                }

                .command-dropdown option {
                    background-color: rgba(0, 15, 30, 0.95);
                    color: #00ffff;
                    padding: 10px 8px; /* Increased vertical padding */
                    font-family: 'Outfit', sans-serif;
                    font-size: 10px;
                    text-transform: uppercase;
                    line-height: 2.2; /* Increased line height for options */
                    height: 30px; /* Fixed height for each option */
                }

                /* Style for dropdown when open (webkit browsers) */
                .command-dropdown::-webkit-listbox {
                    line-height: 2.5;
                }

                /* Animation for dropdown opening */
                @keyframes dropdown-glow {
                    0% { box-shadow: 0 0 5px rgba(0, 255, 255, 0.5); }
                    50% { box-shadow: 0 0 15px rgba(0, 255, 255, 0.8); }
                    100% { box-shadow: 0 0 5px rgba(0, 255, 255, 0.5); }
                }

                .command-dropdown:focus {
                    animation: dropdown-glow 1.5s infinite;
                }

                /* For Firefox */
                @-moz-document url-prefix() {
                    .command-dropdown option {
                        padding: 10px 8px;
                        height: 30px;
                    }
                }

                /* For Chrome/Safari - force more spacing */
                @media screen and (-webkit-min-device-pixel-ratio:0) {
                    .command-dropdown option {
                        margin-top: 3px;
                        margin-bottom: 3px;
                    }
                }

                @media screen and (max-width: 1366px) {
                /* Reposition clearBtn to be next to addWPBtn */
                    html,body{
                        font-size: 10px;
                    }
                    #clearBtnContainer {
                        top: 460px; /* Same top position as addWPContainer */
                        right: 410px; /* Position to the left of addWPBtn with 10px gap */
                        display: none; /* Maintain original display property */
                    }

                    #addWPContainer{
                        top: 460px;
                        right: 220px;
                        display: block;
                    }
                    
                    /* Make sure the buttons don't overlap by adjusting position if needed */
                    #clearBtn, #addWPBtn {
                        width: 180px;
                    }
                }

                @media screen and (min-width:1400px){
                    html,body{
                        font-size: 14px;
                    }
                }
                
                const styleAddition = `
                /* Styles for the action buttons in S.NO column */
                .action-buttons {
                    display: flex;
                    justify-content : space-around;
                    align-items : center ;
                    padding-left : 20px;
                    padding-right : 20px;
                }
                                
                .waypoint-button {
                    width: 22px;
                    height: 22px;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    background-color: rgba(0, 15, 30, 0.95);
                    border: 1px solid #00ffff;
                    border-radius: 4px;
                    color: #00ffff;
                    cursor: pointer;
                    font-size: 14px;
                    margin: 0 1px;
                    transition: all 0.2s ease;
                    padding: 0;
                }

                .waypoint-button:hover {
                    background-color: rgba(0, 255, 255, 0.2);
                    box-shadow: 0 0 8px rgba(0, 255, 255, 0.7);
                }

                .waypoint-button:active {
                    transform: scale(0.95);
                }

                /* Up arrow icon */
                .btn-up::before {
                    content: "▲";
                    font-size: 14px;
                }

                /* Down arrow icon */
                .btn-down::before {
                    content: "▼";
                    font-size: 14px;
                    padding: 1;
                }

                /* Delete icon */
                .btn-delete::before {
                    content: "×";
                    font-size: 18px;
                    font-weight: bold;
                    paddng : 1;
                }

                /* Adjust the S.NO column width to accommodate buttons */
                table th:first-child,
                table td:first-child {
                    min-width: 80px;
                    cursor: pointer;
                }
                `;
                // Add this to your existing JavaScript file or in a <script> tag in your HTML

                // CSS to be injected into your page
                const keyboardStyles = `
                .virtual-keyboard-overlay {
                    position: absolute;
                    bottom: 20px;
                    left: 50%;
                    transform: translateX(-50%);
                    background: rgba(255, 255, 255, 0.95);
                    border-radius: 8px;
                    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
                    padding: 10px;
                    z-index: 1000;
                    width: 300px;
                    display: none;
                }

                .keyboard-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 10px;
                    padding-bottom: 5px;
                    border-bottom: 1px solid #eee;
                }

                .keyboard-title {
                    font-size: 14px;
                    font-weight: bold;
                    color: #333;
                }

                .keyboard-close {
                    background: none;
                    border: none;
                    font-size: 16px;
                    cursor: pointer;
                    color: #777;
                }

                .keyboard-close:hover {
                    color: #333;
                }

                .input-active {
                    border: 2px solid #4CAF50 !important;
                    box-shadow: 0 0 5px rgba(76, 175, 80, 0.5);
                }

                .simple-keyboard {
                    font-size: 16px;
                }

                .simple-keyboard .hg-button {
                    height: 40px;
                    min-width: 40px;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                }

                .keyboard-input-display {
                    width: 100%;
                    padding: 8px;
                    margin-bottom: 10px;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    font-size: 16px;
                    text-align: center;
                    background: #f9f9f9;
                }
                `;
   
                
            </style>
        </head>
        <body>
            <div id="map"></div>

            <div class="leaflet-top leaflet-left">
                <div id="hoverBox">
                    <div id="latDisplay">LAT : ---.------</div>
                    <div id="lngDisplay">LNG: ---.------</div>
                </div>
            </div>
            
            <!-- Home Navigation Box -->
            <div id="homeNavBox">
                <div id="homeInputs">
                    <input type="text" id="latInput" class="homeInput" placeholder="Latitude">
                    <input type="text" id="lngInput" class="homeInput" placeholder="Longitude">
                </div>
                <button id="homeBtn">H</button>
            </div>
            
            <div id="writeMissionContainer">
                <button id = "writeMissionBtn">Write Mission</button>
            </div> 
            
            <div id="saveLoadContainer">
                <button  id="saveBtn">Save</button>
                <button id="loadBtn">Load</button>
            </div>
            
            <div id = "planAttributeContainer">
                <div id = "wpRadiusContainer">
                    <span class = "planAttributeLabel">WP Radius</span>
                    <input type="text" id="wpRadiusInput" class="homeInput" placeholder="Radius (m)" default="100">
                </div>
                
                <div id = "loiterContainer">
                    <span class = "planAttributeLabel">Loiter Radius</span>
                    <input type="text" id="loiterInput" class="homeInput" placeholder="Radius (m)" default="100">
                </div>
                
                <div id = "defaultAltContainer">
                    <span class = "planAttributeLabel">Default Altitude</span>
                    <input type="text" id="defaultAltInput" class="homeInput" placeholder="Altitude (m)" default="100">
                </div>
                
                <div id = "altWrngContainer">
                    <span class = "planAttributeLabel">Altitude Warning</span>
                    <input type="text" id="altWrngInput" class="homeInput" placeholder="Altitude (m)" default="100">
                </div>
                
                <div id = "planBtns">
                    <button id = "verifyHeightBtn">Verify Height</button>
                    <button id = "mavftpBtn">MavFTP</button>
                </div>
            </div> 
            
            <div id="addWPContainer">
                <button id="addWPBtn">Add WP Below</button>
            </div>
            
            <div id="clearBtnContainer">
                <button id="clearBtn">Clear Mission</button>
            </div>

            <div id="tableContainer">
                <table>
                    <thead>
                        <tr>
                            <th>S.NO</th>
                            <th>COMMAND</th>
                            <th></th>
                            <th></th>
                            <th></th>
                            <th></th>
                            <th>LAT</th>
                            <th>LON</th>
                            <th>ALT</th>
                            <th>GRAD %</th>
                            <th>ANGLE</th>
                            <th>DIST</th>
                            <th>AZ</th>
                        </tr>
                    </thead>
                    <tbody id="waypointTableBody"></tbody>
                </table>
            </div>

<script>

document.addEventListener('DOMContentLoaded', function() {
    initMap();
});
document.getElementById('writeMissionBtn').addEventListener('click', sendWaypointsToData);

// Declare waypoints and other necessary variables globally
var waypoints = [];
var regularWaypoints = []; // For waypoints excluding home
var homePoint = null; // Store home point separately
var homePolylines = []; // Array to hold dashed lines from/to home
var routePolyline = null; // Solid line for the route between waypoints
var map = null;
var defaultMap = null;
var bridge;
var markerCount = 0;
var homeMarker = null;
var hasHomePoint = false;
let activeInput = null;
let keyboard = null;

    function sendWaypointsToData() {
        var waypoints = getWaypointsFromMap();
        var waypointsJson = JSON.stringify(waypoints);
        bridge.writeMission(waypointsJson, function(result) {
            console.log("Waypoints sent to DataPage:", result);
        });
    }
    function getWaypointsFromMap() {
        return [homePoint].concat(regularWaypoints);
    }

function safeCallBridge(method, ...args) {
    if (bridge && typeof bridge[method] === 'function') {
        bridge[method](...args);
    } else {
        console.log(`Bridge method ${method} not available or not implemented`);
    }
}

function initMap() {
    // Initialize map
    map = L.map('map', {
        zoomControl: false,
        attributionControl: false
    }).setView([16.2729007, 80.4367554], 16);
    
    // Standard OpenStreetMap tiles
    defaultMap = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
                            maxZoom: 19,
                            opacity: 0.85
    }).addTo(map);
    
    // Add zoom control to top right
    L.control.zoom({
        position: 'topleft'
    }).addTo(map);
        
    // Set up button click handler for resetting waypoints
    document.getElementById('clearBtn').addEventListener('click', function() {
        clearWaypoints();
    });
    
    // Set up home button click handler
    document.getElementById('homeBtn').addEventListener('click', function() {
        goToHome();
    });
    
    document.getElementById('saveBtn').addEventListener('click', function() {
        exportWaypoints();
    });
    
    setupCoordinateKeyboard();

    // Function to add or update home point
    function addHomePoint(lat, lng) {
        // Remove previous home marker if exists
        if (homeMarker) {
            map.removeLayer(homeMarker);
        }
        
        // Create home marker and make it draggable
        homeMarker = L.marker([lat, lng], {
            icon: L.divIcon({
                html: `<div class="home-marker">H</div>`,
                className: '',
                iconSize: [32, 32],
                iconAnchor: [16, 16]
            }),
            draggable: true  // Make home marker draggable
        }).addTo(map);
        
        homeMarker.bindTooltip('Home', {
            permanent: false,
            direction: 'top',
            className: 'custom-tooltip'
        });
        
        // Add drag events for home marker
        homeMarker.on('dragstart', function(e) {
            e.target.getElement().style.opacity = '0.6';
        });
        
        homeMarker.on('drag', function(e) {
            // Update home point coordinates during drag
            const newLat = e.latlng.lat;
            const newLng = e.latlng.lng;
            homePoint = [newLat, newLng];
            updatePolylines();
        });
        
        homeMarker.on('dragend', function(e) {
            // Get new position
            const newLat = e.target.getLatLng().lat;
            const newLng = e.target.getLatLng().lng;
            
            e.target.getElement().style.opacity = '1';
            
            // Update home point coordinates
            homePoint = [newLat, newLng];
            
            // Update input fields
            document.getElementById('latInput').value = newLat.toFixed(6);
            document.getElementById('lngInput').value = newLng.toFixed(6);
            
            // Recalculate distances and bearings for first waypoint
            recalculateDistancesAndBearings();
            
            // Update polylines
            updatePolylines();
            
            // Notify Python bridge if available and implemented
            safeCallBridge('updateHomePoint', newLat, newLng);
        });
        
        // Store home point
        homePoint = [lat, lng];
        hasHomePoint = true;
        
        // Update polylines
        updatePolylines();
        
        // Display the table container for regular waypoints
        if (regularWaypoints.length > 0) {
            document.getElementById("tableContainer").style.display = "block";
            document.getElementById("clearBtnContainer").style.display = "block";
        }
        
        // Update input fields
        document.getElementById('latInput').value = lat.toFixed(6);
        document.getElementById('lngInput').value = lng.toFixed(6);
        
        // Create pulse effect at home position
        var pulseIcon = L.divIcon({
            html: '<div style="width: 60px; height: 60px; border-radius: 50%; border: 3px solid #ff0000; animation: pulse-ring 2s ease-out; position: absolute; top: -30px; left: -30px;"></div>',
            className: 'pulse-icon',
            iconSize: [0, 0]
        });
        
        var pulseMarker = L.marker([lat, lng], { icon: pulseIcon }).addTo(map);
        setTimeout(function() {
            map.removeLayer(pulseMarker);
        }, 2000);
    }

    // Function to navigate to home coordinates
    function goToHome() {
        var lat = parseFloat(document.getElementById('latInput').value);
        var lng = parseFloat(document.getElementById('lngInput').value);
        
        if (isNaN(lat) || isNaN(lng)) {
            alert('Please enter valid latitude and longitude values.');
            return;
        }
        
        // Set map view to the entered coordinates
        map.setView([lat, lng], 16);
        
        // Add/update home point
        addHomePoint(lat, lng);
    }

    // Set up map click handler
    map.on('click', function(e) {
        var lat = e.latlng.lat;
        var lng = e.latlng.lng;
        
        // Check if this is the first point (no home point yet)
        if (!hasHomePoint) {
            // First point becomes home point
            addHomePoint(lat, lng);
        } else {
            // Regular waypoint
            markerCount++;
            const idx = markerCount - 1; // Store the index for use in drag handlers
            
            // Create numbered marker with custom HTML and make it draggable
            var marker = L.marker([lat, lng], {
                icon: L.divIcon({
                    html: `<div class="waypoint-marker">${markerCount}</div>`,
                    className: '', // Empty to prevent default Leaflet styling
                    iconSize: [24, 24],
                    iconAnchor: [12, 12] // Center anchor point
                }),
                draggable: true // Make marker draggable
            }).addTo(map);
            
            marker.bindTooltip(`Waypoint ${markerCount}`, {
                permanent: false,
                direction: 'top',
                className: 'custom-tooltip'
            });
            
            // Add drag events
            marker.on('dragstart', function(e) {
                e.target.getElement().style.opacity = '0.6';
            });
            
            marker.on('drag', function(e) {
                // Update polylines in real-time during drag
                const newLat = e.latlng.lat;
                const newLng = e.latlng.lng;
                regularWaypoints[idx] = [newLat, newLng];
                updatePolylines();
            });
            
            marker.on('dragend', function(e) {
                // Get the new position
                const newLat = e.target.getLatLng().lat;
                const newLng = e.target.getLatLng().lng;
                
                // Reset visual feedback
                e.target.getElement().style.opacity = '1';
                
                // Update the waypoint coordinates in our array
                regularWaypoints[idx] = [newLat, newLng];
                
                // Update the table data
                updateTableCoordinates(idx, newLat, newLng);
                
                // Update distances and bearings in the table
                recalculateDistancesAndBearings();
                
                // Update polylines
                updatePolylines();
                
                // Notify Python bridge if available and implemented
                safeCallBridge('updateWaypoint', idx, newLat, newLng);
            });
            
            // Add to regular waypoints array
            regularWaypoints.push([lat, lng]);
            
            // Update polylines
            updatePolylines();
            
            // Update table with waypoint
            updateTable(lat, lng);
            
            if (bridge) {
                bridge.addWaypoint(lat, lng);
            }
            
            // Create pulse effect at click position
            var pulseIcon = L.divIcon({
                html: '<div style="width: 50px; height: 50px; border-radius: 50%; border: 2px solid #111184; animation: pulse-ring 2s ease-out; position: absolute; top: -25px; left: -25px;"></div>',
                className: 'pulse-icon',
                iconSize: [0, 0]
            });
            
            var pulseMarker = L.marker([lat, lng], { icon: pulseIcon }).addTo(map);
            setTimeout(function() {
                map.removeLayer(pulseMarker);
            }, 2000);
        }
    });

    // Set up hover coordinates 
    map.on('mousemove', function(e) {
        const lat = e.latlng.lat.toFixed(6);
        const lng = e.latlng.lng.toFixed(6);
        document.getElementById('latDisplay').innerText = `LAT: ${lat}`;
        document.getElementById('lngDisplay').innerText = `LNG: ${lng}`;
    });

    function updatePolylines() {
        // Remove existing polylines
        if (routePolyline) {
            map.removeLayer(routePolyline);
        }
        
        homePolylines.forEach(function(line) {
            map.removeLayer(line);
        });
        homePolylines = [];
        
        // If we have a home point and at least one waypoint
        if (hasHomePoint && regularWaypoints.length > 0) {
            // Create dashed line from home to first waypoint
            var homeToFirst = L.polyline([homePoint, regularWaypoints[0]], {
                color: '#111184',
                weight: 3,
                opacity: 1,
                dashArray: '10, 10',
                lineCap: 'round',
                lineJoin: 'round'
            }).addTo(map);
            homePolylines.push(homeToFirst);
            
            // If there's more than one waypoint, create solid polyline for route
            if (regularWaypoints.length > 1) {
                routePolyline = L.polyline(regularWaypoints, {
                    color: '#111184',
                    weight: 3,
                    opacity: 1,
                    lineCap: 'round',
                    lineJoin: 'round'
                }).addTo(map);
                
                // Create dashed line from last waypoint back to home
                var lastToHome = L.polyline([regularWaypoints[regularWaypoints.length - 1], homePoint], {
                    color: '#111184',
                    weight: 3,
                    opacity: 1,
                    dashArray: '10, 10',
                    lineCap: 'round',
                    lineJoin: 'round'
                }).addTo(map);
                homePolylines.push(lastToHome);
            }
        }
    }

    function updateTable(lat, lng) {
        document.getElementById("tableContainer").style.display = "block";
        document.getElementById("clearBtnContainer").style.display = "block";

        var table = document.getElementById("waypointTableBody");
        var row = document.createElement("tr");

        // 1. S.NO
        var numCell = document.createElement("td");
        numCell.innerText = markerCount;
        
        // 2. Command (dropdown)
        var commandCell = document.createElement("td");
        var commandSelect = document.createElement("select");
        commandSelect.className = "command-dropdown";
        var commands = ["Waypoint", "Landing", "Takeoff", "RTL", "Loiter"];
        commands.forEach(function(cmd) {
            var option = document.createElement("option");
            option.value = cmd;
            option.text = cmd;
            commandSelect.appendChild(option);
        });
        commandCell.appendChild(commandSelect);
        
        // 3-6. Empty columns
        var emptyCell1 = document.createElement("td");
        var emptyCell2 = document.createElement("td");
        var emptyCell3 = document.createElement("td");
        var emptyCell4 = document.createElement("td");
        
        // 7. Lat
        var latCell = document.createElement("td");
        latCell.innerText = lat.toFixed(6);
        
        // 8. Lon
        var lngCell = document.createElement("td");
        lngCell.innerText = lng.toFixed(6);
        
        // 9. Alt (default to 0)
        var altCell = document.createElement("td");
        altCell.innerText = "0";
        
        // 10. Grad %
        var gradCell = document.createElement("td");
        gradCell.innerText = "0";
        
        // 11. Angle
        var angleCell = document.createElement("td");
        angleCell.innerText = "0";
        
        // 12. Dist - Calculate distance from previous point if available
        var distCell = document.createElement("td");
        if (regularWaypoints.length > 1) {
            var prevPoint = regularWaypoints[regularWaypoints.length - 2];
            var dist = calculateDistance(prevPoint[0], prevPoint[1], lat, lng);
            distCell.innerText = dist.toFixed(2);
        } else {
            // For first waypoint, calculate distance from home
            var dist = calculateDistance(homePoint[0], homePoint[1], lat, lng);
            distCell.innerText = dist.toFixed(2);
        }
        
        // 13. AZ (Azimuth/bearing)
        var azCell = document.createElement("td");
        if (regularWaypoints.length > 1) {
            var prevPoint = regularWaypoints[regularWaypoints.length - 2];
            var bearing = calculateBearing(prevPoint[0], prevPoint[1], lat, lng);
            azCell.innerText = bearing.toFixed(1);
        } else {
            // For first waypoint, calculate bearing from home
            var bearing = calculateBearing(homePoint[0], homePoint[1], lat, lng);
            azCell.innerText = bearing.toFixed(1);
        }

        // Append all cells to the row
        row.appendChild(numCell);
        row.appendChild(commandCell);
        row.appendChild(emptyCell1);
        row.appendChild(emptyCell2);
        row.appendChild(emptyCell3);
        row.appendChild(emptyCell4);
        row.appendChild(latCell);
        row.appendChild(lngCell);
        row.appendChild(altCell);
        row.appendChild(gradCell);
        row.appendChild(angleCell);
        row.appendChild(distCell);
        row.appendChild(azCell);
        
        table.appendChild(row);
    }

    // Call the function to add waypoint button logic
    addWaypointButtonLogic();
    
    // Add styles for animations
    var styleSheet = document.createElement("style");
    styleSheet.innerText = `
        @keyframes pulse {
            0% {
                transform: scale(0.95);
                opacity: 1;
            }
            70% {
                transform: scale(1.05);
                opacity: 0.8;
            }
            100% {
                transform: scale(0.95);
                opacity: 1;
            }
        }
        
        @keyframes pulse-ring {
            0% {
                transform: scale(0.3);
                opacity: 0.8;
            }
            80%, 100% {
                transform: scale(3);
                opacity: 0;
            }
        }
        
        .custom-tooltip {
            background-color: rgba(0, 0, 0, 0.9);
            border: 1px solid #00ffff;
            border-radius: 6px;
            color: #00ffff;
            font-family: 'lexend-deca', sans-serif;
            font-size: 10px;
            padding: 4px 8px;
            box-shadow: 0 0 10px rgba(0, 255, 255, 0.5);
        }
        
        /* Styles for the action buttons in S.NO column */
        .action-buttons {
            display: flex;
            gap: 3px;
        }
        
        .waypoint-button {
            padding: 2px;
            margin: 0;
            width: 16px;
            height: 16px;
            background-size: contain;
            background-repeat: no-repeat;
            background-position: center;
            border: none;
            cursor: pointer;
        }
        
        .btn-up {
            background-image: url('path/to/up-arrow.png');
        }
        
        .btn-down {
            background-image: url('path/to/down-arrow.png');
        }
        
        .btn-delete {
            background-image: url('path/to/delete-icon.png');
        }
        
        .home-marker {
            display: flex;
            align-items: center;
            justify-content: center;
            width: 32px;
            height: 32px;
            background-color: #ff5555;
            color: white;
            border-radius: 50%;
            font-weight: bold;
            border: 2px solid white;
            box-shadow: 0 0 8px rgba(0, 0, 0, 0.6);
        }
        
        .waypoint-marker {
            display: flex;
            align-items: center;
            justify-content: center;
            width: 24px;
            height: 24px;
            background-color: #111184;
            color: white;
            border-radius: 50%;
            font-weight: bold;
            border: 2px solid white;
            box-shadow: 0 0 8px rgba(0, 0, 0, 0.6);
        }
    `;
    document.head.appendChild(styleSheet);
    
    // Initialize connection to Python
    // Wait for Qt WebChannel to be available
    if (typeof QWebChannel !== 'undefined') {
        new QWebChannel(qt.webChannelTransport, function(channel) {
            bridge = channel.objects.bridge;
            console.log("Bridge connected successfully");
        });
    } else {
        console.error("QWebChannel not available");
    }
}

function setupCoordinateKeyboard() {
    // Create the virtual keyboard container
    const keyboardContainer = document.createElement('div');
    keyboardContainer.id = 'coordinateKeyboard';
    keyboardContainer.className = 'coordinate-keyboard';
    keyboardContainer.style.display = 'none';
    
    // Create the keyboard layout with numeric keys and necessary symbols for coordinates
    const keyboardLayout = `
        <div class="keyboard-header">COORDINATES</div>
        <div class="keyboard-grid">
            <button class="keyboard-key">7</button>
            <button class="keyboard-key">8</button>
            <button class="keyboard-key">9</button>
            <button class="keyboard-key">4</button>
            <button class="keyboard-key">5</button>
            <button class="keyboard-key">6</button>
            <button class="keyboard-key">1</button>
            <button class="keyboard-key">2</button>
            <button class="keyboard-key">3</button>
            <button class="keyboard-key decimal">.</button>
            <button class="keyboard-key">0</button>
            <button class="keyboard-key negative">-</button>
        </div>
        <div class="keyboard-controls">
            <button class="keyboard-key backspace">DEL</button>
            <button class="keyboard-key clear">CLEAR</button>
            <button class="keyboard-key done">DONE</button>
        </div>
    `;
    
    keyboardContainer.innerHTML = keyboardLayout;
    document.body.appendChild(keyboardContainer);
    
    // Add CSS styles for the coordinate keyboard using your color palette
    const styleSheet = document.createElement('style');
    styleSheet.innerText = `
        .coordinate-keyboard {
            position: absolute;
            z-index: 1000;
            background-color: var(--color-black-85, rgba(0, 0, 0, 0.85));
            border-radius: 8px;
            padding: 12px;
            box-shadow: 0 0 10px rgba(0, 0, 0, 0.5);
            border: 1px solid var(--color-cyan-20, rgba(0, 255, 255, 0.2));
            width: 240px;
        }
        
        .keyboard-header {
            color: var(--color-cyan, #00ffff);
            font-family: 'Outfit', sans-serif, Arial;
            text-align: center;
            margin-bottom: 10px;
            font-size: 12px;
            letter-spacing: 1px;
            border-bottom: 1px solid var(--color-cyan-20, rgba(0, 255, 255, 0.2));
            padding-bottom: 6px;
        }
        
        .keyboard-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 8px;
            margin-bottom: 8px;
        }
        
        .keyboard-controls {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 8px;
        }
        
        .keyboard-key {
            background-color: var(--color-black-90, rgba(0, 0, 0, 0.9));
            color: var(--color-cyan, #00ffff);
            border: 1px solid var(--color-cyan-20, rgba(0, 255, 255, 0.2));
            border-radius: 6px;
            font-family: 'Outfit', sans-serif, Arial;
            font-size: 16px;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            transition: background-color 0.15s, transform 0.15s;
        }
        
        .keyboard-key:hover {
            background-color: var(--color-dark-gray, #050505);
            border-color: var(--color-cyan-50, rgba(0, 255, 255, 0.5));
        }
        
        .keyboard-key:active {
            transform: scale(0.95);
        }
        
        .keyboard-key.done {
            background-color: var(--color-deep-blue, #111184);
            color: var(--color-white, #ffffff);
        }
        
        .keyboard-key.backspace, .keyboard-key.clear {
            font-size: 12px;
        }
        
        .keyboard-key.backspace {
            color: var(--color-hot-pink, #ff2e6d);
        }
    `;
    document.head.appendChild(styleSheet);
    
    // Track the currently focused input
    let currentFocusedInput = null;
    
    // Add click event listeners to lat/lng input fields
    const latInput = document.getElementById('latInput');
    const lngInput = document.getElementById('lngInput');
    
    [latInput, lngInput].forEach(input => {
        input.addEventListener('click', function(e) {
            e.stopPropagation();
            currentFocusedInput = this;
            
            // Position the keyboard below the homeNavBox
            const homeNavBox = document.getElementById('homeNavBox');
            const rect = homeNavBox.getBoundingClientRect();
            keyboardContainer.style.top = (rect.bottom + 10) + 'px';
            keyboardContainer.style.left = (rect.left-100) + 'px';
            
            // Show the keyboard
            keyboardContainer.style.display = 'block';
        });
    });
    
    // Add click event listeners to keyboard keys
    const keys = keyboardContainer.querySelectorAll('.keyboard-key');
    keys.forEach(key => {
        key.addEventListener('click', function(e) {
            e.stopPropagation();
            if (!currentFocusedInput) return;
            
            if (this.classList.contains('backspace')) {
                // Delete the last character
                currentFocusedInput.value = currentFocusedInput.value.slice(0, -1);
            } else if (this.classList.contains('clear')) {
                // Clear the input
                currentFocusedInput.value = '';
            } else if (this.classList.contains('done')) {
                // Hide the keyboard
                keyboardContainer.style.display = 'none';
                
                // If we're on lat input and lng is empty, switch to lng
                if (currentFocusedInput === latInput && latInput.value && !lngInput.value) {
                    lngInput.focus();
                    currentFocusedInput = lngInput;
                    return;
                }
            } else {
                // Add the clicked key value to the input
                currentFocusedInput.value += this.textContent;
            }
        });
    });
    
    // Close keyboard when clicking elsewhere
    document.addEventListener('click', function(e) {
        // Check if click is outside the keyboard and the input fields
        if (!keyboardContainer.contains(e.target) && 
            e.target !== latInput && 
            e.target !== lngInput) {
            keyboardContainer.style.display = 'none';
        }
    });
}

function addWaypointButtonLogic() {
    // Add click handler for the S.NO column header
    document.querySelector('table thead th:first-child').addEventListener('click', function() {
        // Hide all button containers and restore serial numbers
        document.querySelectorAll('.action-buttons').forEach(function(buttonContainer) {
            const row = buttonContainer.closest('tr');
            const cellIndex = Array.from(row.cells).indexOf(buttonContainer.closest('td'));
            const originalText = row.dataset.originalSno || (row.rowIndex.toString());
            row.cells[cellIndex].innerHTML = originalText;
        });
    });
    
    // Add event delegation for serial number cell clicks
    document.getElementById('waypointTableBody').addEventListener('click', function(e) {
        const cell = e.target.closest('td');
        if (!cell || cell.cellIndex !== 0 || cell.querySelector('.action-buttons')) return;
        
        // Store original text if not already stored
        const row = cell.closest('tr');
        if (!row.dataset.originalSno) {
            row.dataset.originalSno = cell.textContent;
        }
        
        // Create buttons container
        const buttonContainer = document.createElement('div');
        buttonContainer.className = 'action-buttons';
        buttonContainer.style.display = 'flex'; // Make buttons appear side by side
        buttonContainer.style.justifyContent = 'space-evenly'; // Add small gap between buttons
        
        // Create up button
        const upButton = document.createElement('button');
        upButton.className = 'waypoint-button btn-up';
        upButton.title = 'Move waypoint up';
        upButton.addEventListener('click', function(e) {
            e.stopPropagation();
            moveWaypoint(row.rowIndex - 1, 'up');
        });
        
        // Create down button
        const downButton = document.createElement('button');
        downButton.className = 'waypoint-button btn-down';
        downButton.title = 'Move waypoint down';
        downButton.addEventListener('click', function(e) {
            e.stopPropagation();
            moveWaypoint(row.rowIndex - 1, 'down');
        });
        
        // Create delete button
        const deleteButton = document.createElement('button');
        deleteButton.className = 'waypoint-button btn-delete';
        deleteButton.title = 'Delete waypoint';
        deleteButton.addEventListener('click', function(e) {
            e.stopPropagation();
            deleteWaypoint(row.rowIndex - 1);
        });
        
        // Add buttons to container
        buttonContainer.appendChild(upButton);
        buttonContainer.appendChild(downButton);
        buttonContainer.appendChild(deleteButton);
        
        // Replace cell content with buttons
        cell.innerHTML = '';
        cell.appendChild(buttonContainer);
    });
}

function clearWaypoints() {
    // Remove all waypoint markers from map
    map.eachLayer(function(layer) {
        if (layer instanceof L.Marker && layer !== homeMarker) {
            map.removeLayer(layer);
        }
    });
    
    // Clear waypoints array
    regularWaypoints = [];
    markerCount = 0;
    
    // Remove polylines
    if (routePolyline) {
        map.removeLayer(routePolyline);
        routePolyline = null;
    }
    
    homePolylines.forEach(function(line) {
        map.removeLayer(line);
    });
    homePolylines = [];
    
    // Clear waypoint table
    document.getElementById("waypointTableBody").innerHTML = "";
    
    // Hide table and clear button if no waypoints
    if (!hasHomePoint) {
        document.getElementById("tableContainer").style.display = "none";
        document.getElementById("clearBtnContainer").style.display = "none";
    }
    
    // Notify Python bridge if available
    safeCallBridge('clearWaypoints');
}

function moveWaypoint(index, direction) {
    if (index < 0 || index >= regularWaypoints.length) return;
    
    const table = document.getElementById('waypointTableBody');
    
    if (direction === 'up' && index > 0) {
        // Swap waypoints in the array
        [regularWaypoints[index], regularWaypoints[index-1]] = [regularWaypoints[index-1], regularWaypoints[index]];
        
        // Update table
        swapTableRows(table, index, index-1);
        
        // Update polylines
        updatePolylines();
        
        // Update map markers with correct numbering
        updateMapElements();
        
    } else if (direction === 'down' && index < regularWaypoints.length - 1) {
        // Swap waypoints in the array
        [regularWaypoints[index], regularWaypoints[index+1]] = [regularWaypoints[index+1], regularWaypoints[index]];
        
        // Update table
        swapTableRows(table, index, index+1);
        
        // Update polylines
        updatePolylines();
        
        // Update map markers with correct numbering
        updateMapElements();
    }
}

function swapTableRows(table, idx1, idx2) {
    // Get rows by index
    const row1 = table.rows[idx1];
    const row2 = table.rows[idx2];
    
    if (!row1 || !row2) return;
    
    // Create a placeholder element
    const placeholder = document.createElement('tr');
    
    // Perform the swap
    row1.parentNode.insertBefore(placeholder, row1);
    row2.parentNode.insertBefore(row1, row2.nextSibling);
    placeholder.parentNode.insertBefore(row2, placeholder);
    placeholder.parentNode.removeChild(placeholder);
    
    // Update serial numbers and recalculate distances/bearings
    updateRowNumbers();
    recalculateDistancesAndBearings();
}

function deleteWaypoint(index) {
    if (index < 0 || index >= regularWaypoints.length) return;
    
    // Remove waypoint from array
    regularWaypoints.splice(index, 1);
    
    // Update markers, polyline, and decrement marker count
    markerCount--;
    updateMapElements();
    
    // Remove row from table
    const table = document.getElementById('waypointTableBody');
    table.deleteRow(index);
    
    // Update remaining rows' numbers
    updateRowNumbers();
    recalculateDistancesAndBearings();
    
    // Hide table if no waypoints left
    if (regularWaypoints.length === 0) {
        document.getElementById('tableContainer').style.display = 'none';
        document.getElementById('clearBtnContainer').style.display = 'none';
    }
}

function updateMapElements() {
    // First remove all markers (except home) and polylines
    if (map) {
        map.eachLayer(function(layer) {
            if (layer !== defaultMap && layer !== homeMarker) {
                map.removeLayer(layer);
            }
        });
    }
    
    // Re-add markers with correct numbering and make them draggable
    regularWaypoints.forEach(function(point, idx) {
        const marker = L.marker([point[0], point[1]], {
            icon: L.divIcon({
                html: `<div class="waypoint-marker">${idx + 1}</div>`,
                className: '',
                iconSize: [24, 24],
                iconAnchor: [12, 12]
            }),
            draggable: true  // Make marker draggable
        }).addTo(map);
        
        marker.bindTooltip(`Waypoint ${idx + 1}`, {
            permanent: false,
            direction: 'top',
            className: 'custom-tooltip'
        });
        
        // Add drag events
        marker.on('dragstart', function(e) {
            // Optional: Add visual feedback that dragging has started
            e.target.getElement().style.opacity = '0.6';
        });
        
        marker.on('drag', function(e) {
            // Update polylines in real-time during drag
            const newLat = e.latlng.lat;
            const newLng = e.latlng.lng;
            regularWaypoints[idx] = [newLat, newLng];
            updatePolylines();
        });
        
        marker.on('dragend', function(e) {
            // Get the new position
            const newLat = e.target.getLatLng().lat;
            const newLng = e.target.getLatLng().lng;
            
            // Reset visual feedback
            e.target.getElement().style.opacity = '1';
            
            // Update the waypoint coordinates in our array
            regularWaypoints[idx] = [newLat, newLng];
            
            // Update the table data
            updateTableCoordinates(idx, newLat, newLng);
            
            // Update distances and bearings in the table
            recalculateDistancesAndBearings();
            
            // Update polylines
            updatePolylines();
            
            // Notify Python bridge if available
            if (bridge) {
                bridge.updateWaypoint(idx, newLat, newLng);
            }
        });
    });
    
    // Update polylines
    updatePolylines();
}

function updatePolylines() {
    // Remove existing polylines
    if (routePolyline) {
        map.removeLayer(routePolyline);
    }
    
    homePolylines.forEach(function(line) {
        map.removeLayer(line);
    });
    homePolylines = [];
    
    // If we have a home point and at least one waypoint
    if (hasHomePoint && regularWaypoints.length > 0) {
        // Create dashed line from home to first waypoint
        var homeToFirst = L.polyline([homePoint, regularWaypoints[0]], {
            color: '#111184',
            weight: 3,
            opacity: 1,
            dashArray: '10, 10',
            lineCap: 'round',
            lineJoin: 'round'
        }).addTo(map);
        homePolylines.push(homeToFirst);
        
        // If there's more than one waypoint, create solid polyline for route
        if (regularWaypoints.length > 1) {
            routePolyline = L.polyline(regularWaypoints, {
                color: '#111184',
                weight: 3,
                opacity: 1,
                lineCap: 'round',
                lineJoin: 'round'
            }).addTo(map);
            
            // Create dashed line from last waypoint back to home
            var lastToHome = L.polyline([regularWaypoints[regularWaypoints.length - 1], homePoint], {
                color: '#111184',
                weight: 3,
                opacity: 1,
                dashArray: '10, 10',
                lineCap: 'round',
                lineJoin: 'round'
            }).addTo(map);
            homePolylines.push(lastToHome);
        }
    }
}

function updateRowNumbers() {
    const rows = document.getElementById('waypointTableBody').rows;
    
    for (let i = 0; i < rows.length; i++) {
        const cell = rows[i].cells[0];
        
        // Reset to just the number if buttons are visible
        if (cell.querySelector('.action-buttons')) {
            rows[i].dataset.originalSno = (i + 1).toString();
            
            // Clone the cell to remove event listeners
            const newCell = cell.cloneNode(false);
            newCell.textContent = i + 1;
            cell.parentNode.replaceChild(newCell, cell);
        } else {
            cell.textContent = i + 1;
            rows[i].dataset.originalSno = (i + 1).toString();
        }
    }
}

function recalculateDistancesAndBearings() {
    const table = document.getElementById("waypointTableBody");
    
    // If we have a home point and at least one waypoint
    if (hasHomePoint && regularWaypoints.length > 0) {
        // Calculate for first waypoint (from home)
        if (table.rows[0]) {
            const dist = calculateDistance(homePoint[0], homePoint[1], regularWaypoints[0][0], regularWaypoints[0][1]);
            const bearing = calculateBearing(homePoint[0], homePoint[1], regularWaypoints[0][0], regularWaypoints[0][1]);
            
            table.rows[0].cells[11].innerText = dist.toFixed(2);  // DIST column
            table.rows[0].cells[12].innerText = bearing.toFixed(1);  // AZ column
        }
        
        // Calculate for remaining waypoints
        for (let i = 1; i < regularWaypoints.length; i++) {
            if (table.rows[i]) {
                const prevPoint = regularWaypoints[i-1];
                const currentPoint = regularWaypoints[i];
                
                const dist = calculateDistance(prevPoint[0], prevPoint[1], currentPoint[0], currentPoint[1]);
                const bearing = calculateBearing(prevPoint[0], prevPoint[1], currentPoint[0], currentPoint[1]);
                
                table.rows[i].cells[11].innerText = dist.toFixed(2);  // DIST column
                table.rows[i].cells[12].innerText = bearing.toFixed(1);  // AZ column
            }
        }
    }
}

// Add these helper functions 
function calculateDistance(lat1, lon1, lat2, lon2) {
    const R = 6371000; // Earth radius in meters
    const φ1 = lat1 * Math.PI / 180;
    const φ2 = lat2 * Math.PI / 180;
    const Δφ = (lat2 - lat1) * Math.PI / 180;
    const Δλ = (lon2 - lon1) * Math.PI / 180;

    const a = Math.sin(Δφ/2) * Math.sin(Δφ/2) +
              Math.cos(φ1) * Math.cos(φ2) *
              Math.sin(Δλ/2) * Math.sin(Δλ/2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
    const d = R * c; // distance in meters

    return d;
}

function calculateBearing(lat1, lon1, lat2, lon2) {
    const φ1 = lat1 * Math.PI / 180;
    const φ2 = lat2 * Math.PI / 180;
    const λ1 = lon1 * Math.PI / 180;
    const λ2 = lon2 * Math.PI / 180;

    const y = Math.sin(λ2 - λ1) * Math.cos(φ2);
    const x = Math.cos(φ1) * Math.sin(φ2) -
              Math.sin(φ1) * Math.cos(φ2) * Math.cos(λ2 - λ1);
    const θ = Math.atan2(y, x);
    const bearing = (θ * 180 / Math.PI + 360) % 360; // in degrees

    return bearing;
}

function updateTableCoordinates(index, lat, lng) {
    const table = document.getElementById("waypointTableBody");
    if (table.rows[index]) {
        table.rows[index].cells[6].innerText = lat.toFixed(6);  // LAT column
        table.rows[index].cells[7].innerText = lng.toFixed(6);  // LNG column
    }
}

function exportWaypoints() {
    // Prepare waypoint data for export
    const waypointData = {
        home: homePoint,
        waypoints: regularWaypoints.map((wp, index) => {
            // Get the corresponding table row to extract command type and altitude
            const row = document.getElementById('waypointTableBody').rows[index];
            const commandType = row.cells[1].querySelector('select').value;
            const altitude = parseFloat(row.cells[8].innerText || "0");
            
            return {
                index: index + 1,
                lat: wp[0],
                lng: wp[1],
                alt: altitude,
                command: commandType
            };
        })
    };
    
    // Convert to JSON string
    const jsonString = JSON.stringify(waypointData, null, 2);
    
    // If running in Qt WebView with bridge
    if (bridge && typeof bridge.saveWaypointsWithDialog === 'function') {
        // Call the Python bridge function that will show a file dialog
        bridge.saveWaypointsWithDialog(jsonString);
    } else {
        // Fallback for browser testing - use the browser's built-in save dialog
        const blob = new Blob([jsonString], {type: 'application/json'});
        const url = URL.createObjectURL(blob);
        
        // Create a link element and trigger download with system dialog
        const a = document.createElement('a');
        a.href = url;
        // Let user specify a filename in browser's save dialog
        a.download = 'waypoints.waypoints';
        document.body.appendChild(a);
        a.click();
        
        // Clean up
        setTimeout(() => {
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }, 0);
    }
}


// Add this event listener for the load button
document.getElementById('loadBtn').addEventListener('click', function() {
    // If running in Qt WebView, use the bridge
    if (bridge && typeof bridge.loadWaypointsWithDialog === 'function') {
        bridge.loadWaypointsWithDialog();
    } else {
        // Fallback for browser testing
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = '.json';
        input.onchange = function(event) {
            const file = event.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    try {
                        const jsonString = e.target.result;
                        const waypointData = JSON.parse(jsonString);
                        importWaypoints(waypointData);
                    } catch (error) {
                        alert('Error loading waypoints: ' + error.message);
                    }
                };
                reader.readAsText(file);
            }
        };
        input.click();
    }
});

// Add the importWaypoints function to handle the loaded data
function importWaypoints(waypointData) {
    // Clear existing waypoints first
    clearWaypoints();
    
    // Set home point if it exists in the data
    if (waypointData.home && Array.isArray(waypointData.home) && waypointData.home.length === 2) {
        const homeLat = waypointData.home[0];
        const homeLng = waypointData.home[1];
        
        // Update input fields
        document.getElementById('latInput').value = homeLat.toFixed(6);
        document.getElementById('lngInput').value = homeLng.toFixed(6);
        
        // Set the home point on the map
        if (homeMarker) {
            map.removeLayer(homeMarker);
        }
        
        homeMarker = L.marker([homeLat, homeLng], {
            icon: L.divIcon({
                html: `<div class="home-marker">H</div>`,
                className: '',
                iconSize: [32, 32],
                iconAnchor: [16, 16]
            }),
            draggable: true
        }).addTo(map);
        
        homeMarker.bindTooltip('Home', {
            permanent: false,
            direction: 'top',
            className: 'custom-tooltip'
        });
        
        // Add drag events for home marker (same as in your original code)
        homeMarker.on('dragstart', function(e) {
            e.target.getElement().style.opacity = '0.6';
        });
        
        homeMarker.on('drag', function(e) {
            const newLat = e.latlng.lat;
            const newLng = e.latlng.lng;
            homePoint = [newLat, newLng];
            updatePolylines();
        });
        
        homeMarker.on('dragend', function(e) {
            const newLat = e.target.getLatLng().lat;
            const newLng = e.target.getLatLng().lng;
            
            e.target.getElement().style.opacity = '1';
            
            homePoint = [newLat, newLng];
            
            document.getElementById('latInput').value = newLat.toFixed(6);
            document.getElementById('lngInput').value = newLng.toFixed(6);
            
            recalculateDistancesAndBearings();
            updatePolylines();
            
            safeCallBridge('updateHomePoint', newLat, newLng);
        });
        
        homePoint = [homeLat, homeLng];
        hasHomePoint = true;
        
        // Center map on home point
        map.setView([homeLat, homeLng], 16);
    }
    
    // Add waypoints if they exist in the data
    if (waypointData.waypoints && Array.isArray(waypointData.waypoints)) {
        waypointData.waypoints.forEach(function(wp) {
            // Add waypoint to the map
            markerCount++;
            const idx = markerCount - 1;
            
            // Create marker
            var marker = L.marker([wp.lat, wp.lng], {
                icon: L.divIcon({
                    html: `<div class="waypoint-marker">${markerCount}</div>`,
                    className: '',
                    iconSize: [24, 24],
                    iconAnchor: [12, 12]
                }),
                draggable: true
            }).addTo(map);
            
            marker.bindTooltip(`Waypoint ${markerCount}`, {
                permanent: false,
                direction: 'top',
                className: 'custom-tooltip'
            });
            
            // Add drag events (same as your original code)
            marker.on('dragstart', function(e) {
                e.target.getElement().style.opacity = '0.6';
            });
            
            marker.on('drag', function(e) {
                const newLat = e.latlng.lat;
                const newLng = e.latlng.lng;
                regularWaypoints[idx] = [newLat, newLng];
                updatePolylines();
            });
            
            marker.on('dragend', function(e) {
                const newLat = e.target.getLatLng().lat;
                const newLng = e.target.getLatLng().lng;
                
                e.target.getElement().style.opacity = '1';
                
                regularWaypoints[idx] = [newLat, newLng];
                
                updateTableCoordinates(idx, newLat, newLng);
                recalculateDistancesAndBearings();
                updatePolylines();
                
                safeCallBridge('updateWaypoint', idx, newLat, newLng);
            });
            
            // Add to regular waypoints array
            regularWaypoints.push([wp.lat, wp.lng]);
            
            // Update table (make a special version that sets command type and altitude)
            updateTableWithData(wp.lat, wp.lng, wp.command, wp.alt);
            
            safeCallBridge('addWaypoint', wp.lat, wp.lng);
        });
        
        // Update polylines
        updatePolylines();
    }
}

// Add a new function to update the table with command type and altitude
function updateTableWithData(lat, lng, commandType = 'Waypoint', altitude = 0) {
    document.getElementById("tableContainer").style.display = "block";
    document.getElementById("clearBtnContainer").style.display = "block";

    var table = document.getElementById("waypointTableBody");
    var row = document.createElement("tr");

    // 1. S.NO
    var numCell = document.createElement("td");
    numCell.innerText = markerCount;
    
    // 2. Command (dropdown)
    var commandCell = document.createElement("td");
    var commandSelect = document.createElement("select");
    commandSelect.className = "command-dropdown";
    var commands = ["Waypoint", "Landing", "Takeoff", "RTL", "Loiter"];
    commands.forEach(function(cmd) {
        var option = document.createElement("option");
        option.value = cmd;
        option.text = cmd;
        if (cmd === commandType) {
            option.selected = true;
        }
        commandSelect.appendChild(option);
    });
    commandCell.appendChild(commandSelect);
    
    // 3-6. Empty columns
    var emptyCell1 = document.createElement("td");
    var emptyCell2 = document.createElement("td");
    var emptyCell3 = document.createElement("td");
    var emptyCell4 = document.createElement("td");
    
    // 7. Lat
    var latCell = document.createElement("td");
    latCell.innerText = lat.toFixed(6);
    
    // 8. Lon
    var lngCell = document.createElement("td");
    lngCell.innerText = lng.toFixed(6);
    
    // 9. Alt (use the provided altitude)
    var altCell = document.createElement("td");
    altCell.innerText = altitude.toString();
    
    // 10. Grad %
    var gradCell = document.createElement("td");
    gradCell.innerText = "0";
    
    // 11. Angle
    var angleCell = document.createElement("td");
    angleCell.innerText = "0";
    
    // 12. Dist - Calculate distance from previous point if available
    var distCell = document.createElement("td");
    if (regularWaypoints.length > 1) {
        var prevPoint = regularWaypoints[regularWaypoints.length - 2];
        var dist = calculateDistance(prevPoint[0], prevPoint[1], lat, lng);
        distCell.innerText = dist.toFixed(2);
    } else {
        // For first waypoint, calculate distance from home
        var dist = calculateDistance(homePoint[0], homePoint[1], lat, lng);
        distCell.innerText = dist.toFixed(2);
    }
    
    // 13. AZ (Azimuth/bearing)
    var azCell = document.createElement("td");
    if (regularWaypoints.length > 1) {
        var prevPoint = regularWaypoints[regularWaypoints.length - 2];
        var bearing = calculateBearing(prevPoint[0], prevPoint[1], lat, lng);
        azCell.innerText = bearing.toFixed(1);
    } else {
        // For first waypoint, calculate bearing from home
        var bearing = calculateBearing(homePoint[0], homePoint[1], lat, lng);
        azCell.innerText = bearing.toFixed(1);
    }

    // Append all cells to the row
    row.appendChild(numCell);
    row.appendChild(commandCell);
    row.appendChild(emptyCell1);
    row.appendChild(emptyCell2);
    row.appendChild(emptyCell3);
    row.appendChild(emptyCell4);
    row.appendChild(latCell);
    row.appendChild(lngCell);
    row.appendChild(altCell);
    row.appendChild(gradCell);
    row.appendChild(angleCell);
    row.appendChild(distCell);
    row.appendChild(azCell);
    
    table.appendChild(row);
}

function handleLoadedWaypoints(jsonString) {
    try {
        const waypointData = JSON.parse(jsonString);
        importWaypoints(waypointData);
    } catch (error) {
        console.error("Error parsing loaded waypoints:", error);
        alert('Error loading waypoints: ' + error.message);
    }
}

function initPythonBridge() {
    if (typeof QWebChannel !== 'undefined') {
        new QWebChannel(qt.webChannelTransport, function(channel) {
            bridge = channel.objects.bridge;
            console.log("Bridge connected successfully");
            
            // Connect the waypointsLoaded signal to our handler
            if (bridge && typeof bridge.waypointsLoaded !== 'undefined') {
                bridge.waypointsLoaded.connect(handleLoadedWaypoints);
            }
            
            // Check if the bridge methods exist, and if not, add stub implementations
            if (bridge) {
                if (typeof bridge.updateWaypoint !== 'function') {
                    console.log("Adding stub implementation for updateWaypoint");
                    bridge.updateWaypoint = function(index, lat, lng) {
                        console.log(`Stub: Updating waypoint ${index} to ${lat}, ${lng}`);
                    };
                }
                
                if (typeof bridge.updateHomePoint !== 'function') {
                    console.log("Adding stub implementation for updateHomePoint");
                    bridge.updateHomePoint = function(lat, lng) {
                        console.log(`Stub: Updating home point to ${lat}, ${lng}`);
                    };
                }
            }
        });
    } else {
        console.error("QWebChannel not available");
    }
}

initPythonBridge();

</script>


        </body>
        </html>
        """

        # Set the content to the WebEngineView
        self.view.setHtml(html)
        
        # Enable JavaScript and WebGL
        settings = self.view.page().settings()
        settings.setAttribute(settings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(settings.WebAttribute.WebGLEnabled, True)

    def handle_new_waypoint(self, lat, lng):
        self.waypoints.append((lat, lng))
        #print("Waypoints List:", self.waypoints)
        
    def handle_clear_waypoints(self):
        self.waypoints = []
        #print("Waypoints cleared")
        
    def handle_load_waypoints(self, json_string):
            # Execute JavaScript to import the waypoints
            self.view.page().runJavaScript(f"importWaypoints({json_string});")
    def setup_web_channel(self):
        """Set up the web channel for JavaScript-Python communication"""
        # Create the web channel
        self.channel = QWebChannel()
        
        # Register the waypoint bridge with the channel
        self.channel.registerObject("waypointBridge", self.waypoint_bridge)
        
        # Set the channel on the web engine page
        self.webview.page().setWebChannel(self.channel)
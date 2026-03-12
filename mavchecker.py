import time
import serial.tools.list_ports
from dronekit import connect, APIException

# Common MAVLink baud rates
BAUD_RATES = [57600, 115200, 38400]

# List all available serial ports
def list_serial_ports():
    ports = list(serial.tools.list_ports.comports())
    return [p.device for p in ports]

def try_connection(port, baud):
    print(f"Trying {port} @ {baud} baud...")
    try:
        vehicle = connect(port, baud=baud, wait_ready=True, timeout=30)
        print(f"✅ SUCCESS: Connected to vehicle on {port} @ {baud}")
        vehicle.close()
        return True
    except APIException as e:
        print(f"❌ APIException: {str(e)}")
    except Exception as e:
        print(f"❌ Error: {str(e)}")
    return False

def main():
    ports = list_serial_ports()
    if not ports:
        print("❌ No serial ports found.")
        return

    print("🔍 Scanning available COM ports...")
    for port in ports:
        for baud in BAUD_RATES:
            success = try_connection(port, baud)
            if success:
                print(f"🎯 MAVLink vehicle found on {port} @ {baud}")
                return
    print("❌ No MAVLink-compatible device found.")

if __name__ == "__main__":
    main()

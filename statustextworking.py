from pymavlink import mavutil

def main():
    print("Connecting to SITL at 127.0.0.1:5763...")
    master = mavutil.mavlink_connection('tcp:127.0.0.1:5763')

    print("Waiting for heartbeat...")
    master.wait_heartbeat()
    print(f"Heartbeat received from system (sysid={master.target_system}, compid={master.target_component})")

    print("Listening for STATUSTEXT messages...\n")
    while True:
        msg = master.recv_match(type='STATUSTEXT', blocking=True)
        if msg:
            severity = msg.severity
            text = msg.text
            print(f"[SEVERITY {severity}] {text}")

if __name__ == "__main__":
    main()

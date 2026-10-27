"""
Continuously reads ESP32-CAM detection results from the serial port
and prints them in PyCharm. Type  q  and press Enter to stop.

Install once:   pip install pyserial
"""

import json
import threading
import time
import serial

# ------------------------- SETTINGS -------------------------
PORT = "COM6"          # your ESP32-CAM port
BAUD = 115200          # must match Serial.begin(115200) in the Arduino code
# ------------------------------------------------------------

stop_event = threading.Event()


def wait_for_q():
    """Runs in the background. Type q + Enter in the PyCharm console to stop."""
    while not stop_event.is_set():
        try:
            text = input()
        except EOFError:
            return
        if text.strip().lower() == "q":
            stop_event.set()


def main():
    threading.Thread(target=wait_for_q, daemon=True).start()

    # DTR/RTS must be False BEFORE opening, otherwise the ESP32 is held in reset
    ser = serial.Serial()
    ser.port = PORT
    ser.baudrate = BAUD
    ser.timeout = 1
    ser.dtr = False
    ser.rts = False

    with ser:
        print(f"Connected to {PORT}. Waiting for the ESP32-CAM to boot...")
        time.sleep(3)
        ser.reset_input_buffer()
        print("Listening. Type q and press Enter to stop.\n")

        while not stop_event.is_set():
            raw = ser.readline().decode("utf-8", errors="ignore").strip()

            if not raw.startswith("{"):
                continue                    # skip boot logs / other text

            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue                    # partial line, ignore

            if data.get("src") != "cam":
                continue

            label = data.get("label", "none")
            conf = data.get("conf", 0.0)
            count = data.get("count", 0)
            now = time.strftime("%H:%M:%S")

            print(f"[{now}]  label: {label:<15} conf: {conf:.2f}   count: {count}")

    print("Stopped.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
    except serial.SerialException as e:
        print("Serial error:", e)
        print("Check the COM port name, and close the Arduino Serial Monitor.")
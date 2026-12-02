# test_motors.py
# Type commands to the Pico to check the wiring before using the camera.
#   V 600 0   pan one way for 1 second     V 0 400   tilt one way
#   P         print position               H         go back to zero
#   q         quit

import time
import serial
import serial.tools.list_ports


def find_pico_port():
    for port in serial.tools.list_ports.comports():
        if port.vid == 0x2E8A:
            return port.device
    return None


port = find_pico_port()
if port is None:
    print("Pico not found. Is it plugged in, and is VS Code's Pico window closed?")
    raise SystemExit

pico = serial.Serial(port, 115200, timeout=0)
print("Connected to Pico on", port)

while True:
    command = input("> ").strip()
    if command.lower() == "q":
        break

    if command.upper().startswith("V"):
        # The Pico stops after 0.3 s without a command, so keep sending it for 1 s
        end = time.time() + 1
        while time.time() < end:
            pico.write((command + "\n").encode())
            time.sleep(0.05)
        pico.write(b"S\n")
    elif command:
        pico.write((command + "\n").encode())

    time.sleep(0.1)
    if pico.in_waiting:
        print("Pico:", pico.read(pico.in_waiting).decode(errors="ignore").strip())

pico.write(b"S\n")
pico.close()

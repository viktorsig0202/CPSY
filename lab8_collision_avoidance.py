import time
import curses
from gpiozero import Motor, Robot

# --- IR distance via MCP3008 (Adafruit library) ---
import busio
import digitalio
import board
import adafruit_mcp3xxx.mcp3008 as MCP
from adafruit_mcp3xxx.analog_in import AnalogIn

# === CONFIGURATION ===
NEAR_VOLTAGE = 2.0  # volts considered "too close" (~20 cm)
FILTER_ALPHA = 0.3  # low-pass filter for voltage smoothing
SAMPLE_INTERVAL = 0.05  # seconds between sensor reads


# === Motor pins ===
def build_robot():
    return Robot(
        left=Motor("GPIO27", "GPIO17"),  # Left motor (forward, backward)
        right=Motor("GPIO22", "GPIO23"),  # Right motor (forward, backward)
    )


# === IR sensor channel ===
def build_ir_channel():
    spi = busio.SPI(clock=board.SCK, MISO=board.MISO, MOSI=board.MOSI)
    cs = digitalio.DigitalInOut(board.CE0)  # CE0 (GPIO8 / pin 24)
    mcp = MCP.MCP3008(spi, cs)
    return AnalogIn(mcp, MCP.P0)  # GP2Y0A02YK0F output → CH0


def too_close(voltage: float) -> bool:
    """Return True if an obstacle is within the unsafe range."""
    return voltage >= NEAR_VOLTAGE


def main():
    robot = build_robot()
    chan0 = build_ir_channel()

    stdscr = curses.initscr()
    curses.cbreak()
    stdscr.keypad(True)
    stdscr.nodelay(True)

    stdscr.addstr(0, 2, "WASD to drive, 'e' stop, 'q' quit")
    stdscr.addstr(1, 2, "Fail-safe active (stops <~20 cm)")

    moving_forward = False
    smoothed_v = chan0.voltage  # start with initial reading
    direction = -1

    try:
        while direction != ord("q"):
            stdscr.refresh()
            key = stdscr.getch()
            if key != -1:
                direction = key

            # --- Sensor read + smoothing ---
            raw_v = chan0.voltage
            smoothed_v = FILTER_ALPHA * raw_v + (1 - FILTER_ALPHA) * smoothed_v

            # --- Fail-safe: hard stop if obstacle detected ---
            if moving_forward and too_close(smoothed_v):
                robot.stop()
                moving_forward = False
                stdscr.addstr(2, 2, f"STOP: obstacle!  V={smoothed_v:0.2f} V   ")

            # --- Manual driving keys ---
            if direction == ord("e"):
                robot.stop()
                moving_forward = False
                stdscr.addstr(2, 2, "Manual stop                ")

            elif direction == ord("w"):
                if too_close(smoothed_v):
                    robot.stop()
                    moving_forward = False
                    stdscr.addstr(2, 2, f"Blocked (<20cm)  V={smoothed_v:0.2f} V   ")
                else:
                    robot.forward()
                    moving_forward = True
                    stdscr.addstr(2, 2, "Forward                    ")

            elif direction == ord("s"):
                robot.backward()
                moving_forward = False
                stdscr.addstr(2, 2, "Backward                   ")

            elif direction == ord("a"):
                robot.left()
                moving_forward = False
                stdscr.addstr(2, 2, "Left                       ")

            elif direction == ord("d"):
                robot.right()
                moving_forward = False
                stdscr.addstr(2, 2, "Right                      ")

            # --- Display voltage every loop ---
            stdscr.addstr(3, 2, f"Sensor voltage = {smoothed_v:0.2f} V     ")
            time.sleep(SAMPLE_INTERVAL)

    finally:
        curses.nocbreak()
        stdscr.keypad(False)
        curses.endwin()
        robot.stop()
        print("\nStopped and cleaned up safely.")


if __name__ == "__main__":
    main()

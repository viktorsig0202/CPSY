import time
from gpiozero import Robot
import board, busio
import adafruit_tcs34725

# ---------------- Motors ----------------
robot = Robot(left=("GPIO27", "GPIO17"), right=("GPIO22", "GPIO23"))

# ---------------- RGB Sensor ----------------
i2c = busio.I2C(board.SCL, board.SDA)
rgb = adafruit_tcs34725.TCS34725(i2c)
rgb.integration_time = 50
rgb.gain = 4

# ---------------- Tunables ----------------
BASE_SPEED = 0.036
Kp = 0.15
Kd = 0.05
MAX_TURN = 0.12
SAMPLE_DT = 0.05
FOLLOW_EDGE = "left"
MIN_DRIVE = 0.09
KICK_TIME = 0.3
KICK_POWER = 0.13

# Line lost detection and recovery
LINE_LOST_BRIGHTNESS = 1400  # was 1500 => detect earlier
LINE_LOST_TIME = 0.4
RECOVERY_SPEED = 0.12
RECOVERY_STEP = 0.5  # spin longer to find line
RECOVERY_REVERSE = True
RECOVERY_BACKUP = 0.15  # seconds to reverse before spin
RECOVERY_BACK_SPEED = 0.08


def read_reflect():
    _, _, _, c = rgb.color_raw
    return float(c)


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def calibrate():
    print("Calibration: place on WHITE, press Enter.")
    input()
    w = sum(read_reflect() for _ in range(30)) / 30
    print(f"  White avg: {w:.1f}")

    print("Now place on BLACK line, press Enter.")
    input()
    b = sum(read_reflect() for _ in range(30)) / 30
    print(f"  Black avg: {b:.1f}")

    if w < b:
        w, b = b, w
    target = b + 0.5 * (w - b)
    scale = max(1.0, (w - b))
    print(f"Target(mid): {target:.1f}")
    return target, scale


def search_for_line(direction):
    print("line lost! Searching...")
    # Step 1: reverse slightly to reposition
    robot.backward(RECOVERY_BACK_SPEED)
    time.sleep(RECOVERY_BACKUP)
    robot.stop()
    time.sleep(0.05)

    # Step 2: spin to search
    start = time.monotonic()
    while time.monotonic() - start < RECOVERY_STEP:
        if direction > 0:
            robot.value = (RECOVERY_SPEED, -RECOVERY_SPEED)  # spin right
        else:
            robot.value = (-RECOVERY_SPEED, RECOVERY_SPEED)  # spin left

        val = read_reflect()
        if val < LINE_LOST_BRIGHTNESS - 250:
            print(" Line found again!")
            return True
        time.sleep(0.03)

    robot.stop()
    time.sleep(0.1)
    return False


def main():
    target, scale = calibrate()
    prev_val = read_reflect()
    prev_t = time.monotonic()
    start_time = prev_t
    last_on_line = prev_t
    search_dir = 1  # 1=right, -1=left

    print("\nStarting line following (Ctrl+C to stop)")
    try:
        while True:
            now = time.monotonic()
            val = read_reflect()
            dt = max(1e-3, now - prev_t)

            # --- Lost detection ---
            if val > LINE_LOST_BRIGHTNESS:
                if now - last_on_line > LINE_LOST_TIME:
                    found = search_for_line(search_dir)
                    search_dir *= -1 if RECOVERY_REVERSE else 1
                    if not found:
                        continue
                else:
                    robot.stop()
                    time.sleep(0.05)
                    continue
            else:
                last_on_line = now

            # --- PD control ---
            err = (target - val) / scale
            d_err = (prev_val - val) / (scale * dt)
            sign = +1 if FOLLOW_EDGE == "left" else -1
            steer = sign * (Kp * err + Kd * d_err)
            steer = clamp(steer, -MAX_TURN, MAX_TURN)
            if abs(steer) < 0.02:
                steer = 0

            base = BASE_SPEED * (1.0 - 0.4 * abs(steer) / MAX_TURN)
            left = clamp(base - steer, 0.0, 1.0)
            right = clamp(base + steer, 0.0, 1.0)

            if now - start_time < KICK_TIME:
                left = right = KICK_POWER
            if left < MIN_DRIVE and right < MIN_DRIVE:
                left = right = MIN_DRIVE

            robot.value = (left, right)

            print(
                f"Brightness={val:.0f} | Err={err:+.2f} | steer={steer:+.2f} | L={left:.2f} | R={right:.2f}"
            )

            prev_val, prev_t = val, now
            time.sleep(SAMPLE_DT)

    except KeyboardInterrupt:
        robot.stop()
        print("\nStopped safely.")


if __name__ == "__main__":
    main()

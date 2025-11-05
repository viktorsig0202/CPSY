from gpiozero import Motor, RotaryEncoder
from simple_pid import PID
import time

# ===== CONFIGURATION =====
COUNTS_PER_REV = 700
TIME_INTERVAL = 0.1  # seconds
TARGET_RPM = 100  # try 30–60 for testing

# ===== PIN SETUP =====
left_motor = Motor(forward=27, backward=17, pwm=True)
right_motor = Motor(forward=22, backward=23, pwm=True)

left_enc = RotaryEncoder(19, 13, max_steps=0)
right_enc = RotaryEncoder(5, 6, max_steps=0)

# ===== PID SETUP =====
Kp, Ki, Kd = 0.5, 0.05, 0.01
pid_L = PID(Kp, Ki, Kd, setpoint=TARGET_RPM)
pid_R = PID(Kp, Ki, Kd, setpoint=TARGET_RPM)
pid_L.output_limits = (-100, 100)  # percent PWM
pid_R.output_limits = (-100, 100)
pid_L.sample_time = TIME_INTERVAL
pid_R.sample_time = TIME_INTERVAL


# ===== FUNCTIONS =====
def calculate_rpm(encoder, interval):
    steps = encoder.steps
    encoder.steps = 0
    counts_per_sec = steps / interval
    return (counts_per_sec / COUNTS_PER_REV) * 60.0


def set_motor_speed(motor, speed_percent):
    # Convert -100..100 -> motor.forward/backward PWM
    if speed_percent > 0:
        motor.forward(min(speed_percent, 100) / 100.0)
    elif speed_percent < 0:
        motor.backward(min(abs(speed_percent), 100) / 100.0)
    else:
        motor.stop()


# ===== MAIN LOOP =====
print("Running PID RPM control (press Ctrl+C to stop)")
try:
    while True:
        start = time.time()

        left_rpm = calculate_rpm(left_enc, TIME_INTERVAL)
        right_rpm = calculate_rpm(right_enc, TIME_INTERVAL)

        left_out = pid_L(left_rpm)
        right_out = pid_R(right_rpm)

        set_motor_speed(left_motor, left_out)
        set_motor_speed(right_motor, right_out)

        print(
            f"L={left_rpm:6.1f} RPM | R={right_rpm:6.1f} RPM | PWM_L={left_out:+6.1f}% | PWM_R={right_out:+6.1f}%"
        )

        elapsed = time.time() - start
        time.sleep(max(0, TIME_INTERVAL - elapsed))

except KeyboardInterrupt:
    left_motor.stop()
    right_motor.stop()
    print("\nStopped PID control.")

from gpiozero import RotaryEncoder
from time import time, sleep

# Correct hardware mapping
left_enc = RotaryEncoder(19, 13, max_steps=0)
right_enc = RotaryEncoder(5, 6, max_steps=0)

lastL = left_enc.steps
lastR = right_enc.steps
lastt = time()

print("Encoder speed test (forward = positive for both wheels). Press Ctrl+C to stop.")

try:
    while True:
        sleep(0.1)
        t = time()
        dt = t - lastt
        if dt <= 0:
            continue

        dL = left_enc.steps - lastL
        dR = right_enc.steps - lastR

        L = dL / dt
        R = dR / dt

        print(
            f"L={L:8.2f}  R={R:8.2f} steps/s  (L_steps={left_enc.steps:6d}, R_steps={right_enc.steps:6d})"
        )

        lastL = left_enc.steps
        lastR = right_enc.steps
        lastt = t

except KeyboardInterrupt:
    print("\nStopped encoder test.")

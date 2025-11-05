import board, busio, time
import adafruit_tcs34725

i2c = busio.I2C(board.SCL, board.SDA)
tcs = adafruit_tcs34725.TCS34725(i2c)
tcs.integration_time = 50
tcs.gain = 4

print("Move sensor over white/black surfaces (Ctrl+C to stop)")
while True:
    _, _, _, c = tcs.color_raw
    print(f"Brightness: {c:.0f}")
    time.sleep(0.2)

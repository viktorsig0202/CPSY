from gpiozero import Robot
from time import sleep


robot = Robot(left=(17, 27), right=(22, 23))

print("Forward")
robot.forward()
sleep(1)

print("Backward")
robot.backward()
sleep(1)

print("Left turn")
robot.left()
sleep(1)

print("Right turn")
robot.right()
sleep(1)

robot.stop()
print("Done.")

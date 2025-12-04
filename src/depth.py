#!/usr/bin/env python

"""
  Author: Alberto Quattrini Li
  Affiliation: AFRL - University of South Carolina
  Date: 06/20/2016

  Description:
  Publishes sensor reading from the depth sensor.

  Usage:
  sudo python depth.py

  or

  rosrun depth_node_py run_node.sh

  Note:
  sudo is necessary for Adafruit driver to work properly.
"""

import signal # To control Ctrl+C.
import sys # exit.

# Drivers.
import Adafruit_GPIO.FT232H as FT232H
import Adafruit_GPIO as GPIO
import bar30.BAR30 as BAR30

import rospy
from sensor_msgs.msg import FluidPressure
from sensor_msgs.msg import Temperature
from depth_node_py.msg import Depth

# MACROS
# Strings for topics.
SENSOR_NAME = 'bar30'
TOPIC_SEPARATOR = '/'
PRESSURE_TOPIC_NAME = 'pressure'
TEMPERATURE_TOPIC_NAME = 'temperature'
DEPTH_TOPIC_NAME = 'depth'

# Parameter for hardware.
I2C_GPIO_PIN = 8 # GPIO Pin attached to the i2c wires.

# Parameters for pressure sensor.
DENSITY_DEFAULT = "sea"

# Parameters for node.
POLL_FREQUENCY = 10 # Frequency for polling data. Note that the lower bound
                    # depends on the actual sensor frequency.
# END MACROS.

def signal_handler(received_signal, frame):
    """Handling of the signal Ctrl+C to turn the GPIO off.
    """
    print 'You pressed Ctrl+C!'

    sys.exit(0)

def sensor_termination(ft232h):
    """Terminates the sensor.
    """
    global I2C_GPIO_PIN

    # Turn off the GPIO.
    ft232h.output(I2C_GPIO_PIN, GPIO.LOW)

def sensor_initialization(density=DENSITY_DEFAULT):
    """Initialization of the sensor.

    Args:
        density (string): density in which the pressure sensor is used
        {[sea],fresh,air}.

    Returns:
        The objects ft232h and BAR30.
    """
    # Temporarily disable FTDI serial drivers.
    FT232H.use_FT232H()

    # Find the first FT232H device.
    ft232h = FT232H.FT232H()

    # Configure digital inputs and outputs using the setup function.
    # Note that pin numbers 0 to 15 map to pins D0 to D7 then C0 to C7 on the board.
    ft232h.setup(I2C_GPIO_PIN, GPIO.OUT)  # Make pin C0 a digital output.
    ft232h.output(I2C_GPIO_PIN, GPIO.HIGH)

    # Initialize the sensor.
    sensor = BAR30.MS5837(i2c=ft232h, density=density)

    return ft232h, sensor

def publish_data_from_depth_sensor():
    """Code that publishes the data from the depth sensor.
    """
    global I2C_GPIO_PIN

    # Instantiating publishers.
    pressure_pub = rospy.Publisher(
        TOPIC_SEPARATOR.join([SENSOR_NAME, PRESSURE_TOPIC_NAME]),
        FluidPressure, queue_size=10)
    temperature_pub = rospy.Publisher(
        TOPIC_SEPARATOR.join([SENSOR_NAME, TEMPERATURE_TOPIC_NAME]),
        Temperature, queue_size=10)
    depth_pub = rospy.Publisher(
        TOPIC_SEPARATOR.join([SENSOR_NAME, DEPTH_TOPIC_NAME]),
        Depth, queue_size=10)

    # Start the node.
    rospy.init_node('bar30_talker', anonymous=True)

    # Get parameters.
    frequency = rospy.get_param('poll_frequency', POLL_FREQUENCY) # Frequency to read sensor.
    density = rospy.get_param('density', DENSITY_DEFAULT) # Density where sensor is deployed.

    rospy.loginfo("Density %s." % (density))

    # Initialize sensor.
    ft232h, sensor = sensor_initialization()

    # Check if sensor exists.
    if not sensor:
        rospy.logerr("Sensor not created.")
        sys.exit(-1)

    node = rospy.Rate(frequency)

    # Loop.
    while not rospy.is_shutdown():
        # Creation of the messages.
        pressure_msg = FluidPressure()
        temperature_msg = Temperature()
        depth_msg = Depth() #create the array that holds all of the wifi signals
        try:
            # Reading of the sensor.
            sensor.read()

            # Populating the messages with the data.
            time = rospy.get_rostime()
            pressure_msg.header.stamp = time
            pressure_msg.header.frame_id = '0'
            pressure_msg.fluid_pressure = sensor.pressure() # Pascals.
            pressure_msg.variance = 0 # Variance unknown.
            temperature_msg.header.stamp = time
            temperature_msg.header.frame_id = '0'
            temperature_msg.temperature = sensor.temperature() # Celsius.
            temperature_msg.variance = 0 # Variance unknown.
            depth_msg.header.stamp = time
            depth_msg.header.frame_id = '1'
            depth_msg.depth = sensor.depth()
            depth_msg.depth_variance = 0 # Variance unknown.
            depth_msg.altitude = sensor.altitude()
            depth_msg.altitude_variance = 0 # Variance unknown.

            # For logging purpose.
            rospy.logdebug(time)
            rospy.logdebug('Pressure = {0:0.2f} Pa'.format(sensor.pressure()))
            rospy.logdebug('Temp = {0:0.2f} *C'.format(sensor.temperature()))
            rospy.logdebug('Depth = {0:0.2f} m'.format(sensor.depth()))
            rospy.logdebug('Altitude = {0:0.2f} m'.format(sensor.altitude()))

            # Publish ROS messages.
            pressure_pub.publish(pressure_msg)
            temperature_pub.publish(temperature_msg)
            depth_pub.publish(depth_msg)

        except:
            # Error when reading data.
            rospy.logerr("Exception when reading depth data.")

        # Keep the frequency.
        node.sleep()

    # Terminate sensor.
    sensor_termination(ft232h)


if __name__ == '__main__':
    publish_data_from_depth_sensor()

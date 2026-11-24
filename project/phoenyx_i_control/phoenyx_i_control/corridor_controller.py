import math

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

TEST_LINEAR_SPEED = 0.1
TEST_ANGULAR_SPEED = 0.3


class CorridorController(Node):
    def __init__(self):
        super().__init__('corridor_controller')
        self.left_distance = math.inf
        self.front_distance = math.inf
        self.right_distance = math.inf
        self.scan_subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.process_scan,
            qos_profile_sensor_data,
        )
        self.velocity_publisher = self.create_publisher(Twist, '/cmd_vel', 10)

        self.declare_parameter('test_motion', '')
        test_motion = self.get_parameter('test_motion').value
        test_commands = {
            'forward': (TEST_LINEAR_SPEED, 0.0),
            'backward': (-TEST_LINEAR_SPEED, 0.0),
            'left': (0.0, TEST_ANGULAR_SPEED),
            'right': (0.0, -TEST_ANGULAR_SPEED),
            'stop': (0.0, 0.0),
        }
        self.test_timer = None
        if test_motion in test_commands:
            self.test_linear_speed, self.test_angular_speed = test_commands[test_motion]
            self.test_ticks = 0
            self.test_timer = self.create_timer(0.1, self.run_movement_test)
            self.get_logger().info(f'Testing {test_motion} for one second')
        elif test_motion:
            self.get_logger().error(f'Unknown test_motion: {test_motion}')

        self.get_logger().info('Controller ready')

    def get_sensor_distance(self, scan, start_angle_deg, end_angle_deg):
        start = math.radians(start_angle_deg)
        end = math.radians(end_angle_deg)
        nearest = math.inf

        for index, distance in enumerate(scan.ranges):
            angle = scan.angle_min + index * scan.angle_increment

            if (
                start <= angle <= end
                and math.isfinite(distance)
                and scan.range_min <= distance <= scan.range_max
            ):
                nearest = min(nearest, distance)

        return nearest

    @staticmethod
    def format_distance(distance):
        if math.isfinite(distance):
            return f'{distance:.2f} m'
        return 'no valid reading'

    def process_scan(self, scan):
        self.left_distance = self.get_sensor_distance(scan, 30, 90)
        self.front_distance = self.get_sensor_distance(scan, -30, 30)
        self.right_distance = self.get_sensor_distance(scan, -90, -30)

        self.get_logger().info(
            f'LEFT: {self.format_distance(self.left_distance)} | '
            f'FRONT: {self.format_distance(self.front_distance)} | '
            f'RIGHT: {self.format_distance(self.right_distance)}'
        )

    def pid_control(self):
        pass

    def publish_velocity(self, linear_speed=0.0, angular_speed=0.0):
        command = Twist()
        command.linear.x = linear_speed
        command.angular.z = angular_speed
        self.velocity_publisher.publish(command)

    def run_movement_test(self):
        if self.test_ticks < 10:
            self.publish_velocity(self.test_linear_speed, self.test_angular_speed)
            self.test_ticks += 1
        else:
            self.publish_velocity()
            self.test_timer.cancel()
            self.get_logger().info('Movement test complete; rover stopped')


def main():
    rclpy.init()
    node = CorridorController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node.test_timer is not None:
            node.test_timer.cancel()
        if rclpy.ok():
            node.publish_velocity()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()

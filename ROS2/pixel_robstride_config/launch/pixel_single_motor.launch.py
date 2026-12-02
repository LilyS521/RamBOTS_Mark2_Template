"""Guarded ROS 2 single-RS03/RS04 bench bring-up.

Not read-only: the RobStride hardware plugin enables the actuator at activation.
Default launch mode does nothing. Real hardware activation requires arm:=true,
a fully reviewed configuration, and a real CAN interface that passes preflight.
"""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, LogInfo, OpaqueFunction
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from pixel_robstride_config.bench import (
    BenchError, check_can_interface, load_bench_config, render_motor_description,
)


def _maybe_start(context, *args, **kwargs):
    armed = LaunchConfiguration("arm").perform(context).strip().lower()
    if armed != "true":
        return [LogInfo(msg="Pixel bench launch is DISARMED. No motor or CAN node started. "
                       "To start real hardware, first validate the bench configuration "
                       "and explicitly pass arm:=true.")]

    interface = LaunchConfiguration("interface").perform(context)
    filename = LaunchConfiguration("config").perform(context)
    if not filename:
        raise BenchError("Provide config:=/absolute/path/to/reviewed_bench.yaml")

    config = load_bench_config(filename, require_approval=True)
    check_can_interface(interface)
    share = Path(get_package_share_directory("pixel_robstride_config"))
    description = render_motor_description(share, config)
    controllers = str(share / "config" / (
        "controllers.yaml" if config["model"] == "RS03" else "controllers_rs04.yaml"))
    socketcan = Path(get_package_share_directory("ros2_socketcan"))

    # CAUTION: Hardware activation is motor ENABLE, even though no motion-command
    # controller is launched. A real mechanical E-stop is necessary.
    return [
        LogInfo(msg=f"ARMED: starting real Pixel {config['model']} motor CAN ID "
                    f"{config['can_id']} on {interface}. Do not leave unattended."),
        IncludeLaunchDescription(
            AnyLaunchDescriptionSource(str(socketcan / "launch" / "socket_can_bridge.launch.xml")),
            launch_arguments={"interface": interface, "receiver_interval_sec": "0.05"}.items(),
        ),
        Node(
            package="robot_state_publisher", executable="robot_state_publisher",
            parameters=[{"robot_description": description}], output="screen",
        ),
        Node(
            package="controller_manager", executable="ros2_control_node",
            parameters=[controllers],
            remappings=[("~/robot_description", "/robot_description")],
            output="screen",
        ),
        Node(
            package="controller_manager", executable="spawner",
            arguments=["joint_state_broadcaster", "--controller-manager", "/controller_manager",
                       "--param-file", controllers],
            output="screen",
        ),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("arm", default_value="false",
                              description="Set true ONLY for reviewed physical bench operation"),
        DeclareLaunchArgument("config", default_value="",
                              description="Absolute path to reviewed bench YAML"),
        DeclareLaunchArgument("interface", default_value="can0",
                              description="Real 1 Mbit/s SocketCAN device (vcan is rejected)"),
        OpaqueFunction(function=_maybe_start),
    ])

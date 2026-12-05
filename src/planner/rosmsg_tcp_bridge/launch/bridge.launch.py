"""Communication-only launch for drone 3; does not start flight control."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    defaults = {
        'drone_id': '2',
        'local_ip': '192.168.0.207',
        'next_drone_ip': '',
        'multicast_ip': '224.0.0.255',
        'odom_topic': '/odom_global_001',
        'odom_max_freq': '70.0',
        'udp_port': '8091',
    }
    arguments = [DeclareLaunchArgument(name, default_value=value)
                 for name, value in defaults.items()]
    bridge = Node(
        package='rosmsg_tcp_bridge', executable='bridge_node',
        name=['drone_', LaunchConfiguration('drone_id'), '_bridge_node'],
        output='screen',
        parameters=[{
            'udp_port': ParameterValue(LaunchConfiguration('udp_port'), value_type=int),
            'drone_id': ParameterValue(LaunchConfiguration('drone_id'), value_type=int),
            'local_ip': LaunchConfiguration('local_ip'),
            'next_drone_ip': ParameterValue(LaunchConfiguration('next_drone_ip'), value_type=str),
            'multicast_ip': LaunchConfiguration('multicast_ip'),
            'odom_max_freq': ParameterValue(LaunchConfiguration('odom_max_freq'), value_type=float),
        }],
        remappings=[('my_odom', LaunchConfiguration('odom_topic'))],
    )
    return LaunchDescription([*arguments, bridge])

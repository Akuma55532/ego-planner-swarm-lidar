import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    launch_dir = os.path.join(get_package_share_directory('ego_planner'), 'launch')
    defaults = {
        'drone_id': '0',
        # 沿用机载全局里程计，仅点云来自 Super-LIO；话题可在启动时覆盖。
        'odom_topic': '/odom_global_001',
        'cloud_topic': '/lio/cloud_world',
        'cloud_topic_body': 'cloud_body',
        'pos_cmd_topic': '/planning/pos_cmd',
        'map_size_x': '50.0',
        'map_size_y': '50.0',
        'map_size_z': '3.0',
        'map_offset_x': '0.0',
        'map_offset_y': '0.0',
        'map_offset_z': '0.0',
        'obj_num': '10',
        'use_rviz': 'false',
        'next_drone_ip': '192.168.0.208',
        'local_ip': '192.168.0.207',
        'multicast_ip': '224.0.0.255',
        'udp_port': '8091',
    }
    arguments = [DeclareLaunchArgument(name, default_value=value)
                 for name, value in defaults.items()]
    drone_id = LaunchConfiguration('drone_id')
    planner = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(launch_dir, 'advanced_param_real.launch.py')),
        launch_arguments={
            'drone_id': drone_id,
            'odometry_topic': LaunchConfiguration('odom_topic'),
            'cloud_topic': LaunchConfiguration('cloud_topic'),
            'cloud_topic_body': LaunchConfiguration('cloud_topic_body'),
            'map_size_x_': LaunchConfiguration('map_size_x'),
            'map_size_y_': LaunchConfiguration('map_size_y'),
            'map_size_z_': LaunchConfiguration('map_size_z'),
            'map_offset_x_': LaunchConfiguration('map_offset_x'),
            'map_offset_y_': LaunchConfiguration('map_offset_y'),
            'map_offset_z_': LaunchConfiguration('map_offset_z'),
            'obj_num_set': LaunchConfiguration('obj_num'),
            # 手动目标模式：等待 /move_base_simple/goal，不执行预设航点。
            'flight_type': '1',
            # 速度、加速度和规划视距沿用旧机配置，单位依次为 m/s、m/s²、m。
            'max_vel': '0.5',
            'max_acc': '1.5',
            'planning_horizon': '6.0',
        }.items(),
    )
    trajectory_server = Node(
        package='ego_planner', executable='traj_server',
        name=['drone_', drone_id, '_traj_server'], output='screen',
        remappings=[
            ('planning/bspline', ['drone_', drone_id, '_planning/bspline']),
            ('position_cmd', LaunchConfiguration('pos_cmd_topic')),
        ],
        parameters=[{'traj_server/time_forward': 1.0}],
    )

    waypoint_generator_node = Node(
        package='waypoint_generator',
        executable='waypoint_generator',
        name='waypoint_generator',
        output='screen',
        parameters=[
            {'waypoint_type': 'manual-lonely-waypoint'}
        ],
        remappings=[
            ('odom', LaunchConfiguration('odom_topic')),
            ('goal', '/move_base_simple/goal'),
            ('traj_start_trigger', '/traj_start_trigger'),
        ]
    )

    # 读取config文件
    camera_file = os.path.join(
        get_package_share_directory('drone_detect'),
        'config',
        'camera.yaml'
    )
    default_file = os.path.join(
        get_package_share_directory('drone_detect'),
        'config',
        'default.yaml'
    )
    drone_detect_node = Node(
        package='drone_detect',
        executable='drone_detect',
        name='test_drone_detect',
        output='screen',
        parameters=[
            {'my_id': drone_id},
            {'debug_flag': True},
            camera_file,
            default_file
        ],
        remappings=[
            ('odometry', LaunchConfiguration('odom_topic')),
            ('depth', '/camera/depth/image_rect_raw'),
        ]
    )

    bridge_node = Node(
        package='rosmsg_tcp_bridge',
        executable='bridge_node',
        name=['drone_', drone_id, '_bridge_node'],
        output='screen',
        parameters=[
            {'next_drone_ip': ParameterValue(LaunchConfiguration('next_drone_ip'), value_type=str)},
            {'local_ip': LaunchConfiguration('local_ip')},
            {'multicast_ip': LaunchConfiguration('multicast_ip')},
            {'drone_id': drone_id},
            {'odom_max_freq': 70.0},
            {'udp_port': ParameterValue(LaunchConfiguration('udp_port'), value_type=int)}
        ],
        remappings=[
            ('position_cmd', LaunchConfiguration('pos_cmd_topic')),
            ('planning/bspline', ['drone_', drone_id, '_planning/bspline']),
            ('my_odom', LaunchConfiguration('odom_topic'))
        ]
    )

    rviz = Node(
        package='rviz2', executable='rviz2',
        arguments=['-d', os.path.join(launch_dir, 'super_lio.rviz')],
        remappings=[
            ('/odom_global_001', LaunchConfiguration('odom_topic')),
            ('/lio/cloud_world', LaunchConfiguration('cloud_topic')),
            ('cloud_body', LaunchConfiguration('cloud_topic_body')),
            ('/local_obstacles', ['drone_', drone_id, '_grid/grid_map/occupancy_inflate']),
            ('/planned_path', ['drone_', drone_id, '_plan_vis/optimal_list']),
        ],
        condition=IfCondition(LaunchConfiguration('use_rviz')),
    )
    # 定位与点云由机载节点提供；这里不启动模拟器或地图生成器。
    return LaunchDescription([*arguments, planner, trajectory_server, waypoint_generator_node, drone_detect_node, bridge_node, rviz])

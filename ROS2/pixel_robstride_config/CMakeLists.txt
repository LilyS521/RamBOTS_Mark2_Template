cmake_minimum_required(VERSION 3.8)
project(pixel_robstride_config)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY description config
  DESTINATION share/${PROJECT_NAME}
)


if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(
    test_pixel_motor_configs
    test/test_pixel_motor_configs.py
  )
endif()

ament_package()

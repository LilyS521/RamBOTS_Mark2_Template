cmake_minimum_required(VERSION 3.8)
project(pixel_robstride_config)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

ament_python_install_package(${PROJECT_NAME})

install(
  DIRECTORY description config launch docs
  DESTINATION share/${PROJECT_NAME}
)

install(PROGRAMS
  scripts/pixel_bench_preflight
  DESTINATION lib/${PROJECT_NAME}
)

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(
    test_pixel_motor_configs
    test/test_pixel_motor_configs.py
  )
  ament_add_pytest_test(
    test_pixel_bench_validation
    test/test_pixel_bench_validation.py
  )
endif()

ament_package()

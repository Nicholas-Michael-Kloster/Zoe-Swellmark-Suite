find_package(Threads REQUIRED)

add_library(am1_sensors STATIC
    src/daemons/sensor_interfaces/knee_exo_iface.cpp
    src/daemons/sensor_interfaces/imu_iface.cpp
    src/daemons/sensor_interfaces/hr_iface.cpp
)

target_include_directories(am1_sensors PUBLIC
    "${CMAKE_CURRENT_SOURCE_DIR}/src"
)

target_link_libraries(am1_sensors PUBLIC
    am1_features_io
    am1_scoring
)

add_executable(edge_daemon
    src/daemons/edge_daemon.cpp
)

target_link_libraries(edge_daemon PRIVATE
    am1_sensors
    am1_web
    am1_features_io
    am1_scoring
    Threads::Threads
)

target_compile_definitions(edge_daemon PRIVATE
    AM1_DEFAULT_STATIC_DIR="${CMAKE_CURRENT_SOURCE_DIR}/src/web/static"
)

add_executable(test_daemon_and_web
    tests/test_daemon_and_web.cpp
)

target_link_libraries(test_daemon_and_web PRIVATE
    am1_sensors
    am1_web
    am1_features_io
    am1_scoring
    Threads::Threads
)

target_compile_definitions(test_daemon_and_web PRIVATE
    AM1_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}"
    AM1_BUILD_DIR="${CMAKE_CURRENT_BINARY_DIR}"
)

add_test(NAME test_daemon_and_web COMMAND test_daemon_and_web)

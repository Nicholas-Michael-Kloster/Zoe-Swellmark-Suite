add_library(am1_scoring STATIC
    src/scoring/autonomy_score.cpp
    src/scoring/knee_gait.cpp
    src/scoring/ankle_gait.cpp
    src/scoring/arm_reach.cpp
    src/scoring/wc_drive.cpp
    src/scoring/functional_task.cpp
    src/scoring/sit_to_stand.cpp
    src/scoring/unassisted_gait.cpp
    src/scoring/a_tau.cpp
)

target_include_directories(am1_scoring PUBLIC
    "${CMAKE_CURRENT_SOURCE_DIR}/src"
)

add_executable(test_scoring tests/test_scoring.cpp)
target_link_libraries(test_scoring PRIVATE am1_scoring)
add_test(NAME test_scoring COMMAND test_scoring "${CMAKE_CURRENT_SOURCE_DIR}/data")

add_executable(test_a_tau tests/test_a_tau.cpp)
target_link_libraries(test_a_tau PRIVATE am1_scoring)
add_test(NAME test_a_tau COMMAND test_a_tau)

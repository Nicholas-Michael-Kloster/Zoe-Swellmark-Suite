add_executable(test_cli_and_sim
    tests/test_cli_and_sim.cpp
)

target_link_libraries(test_cli_and_sim PRIVATE
    am1_features_io
    am1_scoring
)

target_compile_definitions(test_cli_and_sim PRIVATE
    AM1_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}"
    AM1_BUILD_DIR="${CMAKE_CURRENT_BINARY_DIR}"
)

add_test(NAME test_cli_and_sim COMMAND test_cli_and_sim)

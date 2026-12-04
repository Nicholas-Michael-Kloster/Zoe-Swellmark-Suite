add_executable(knee_autonomy
    src/cli/knee_autonomy_cli.cpp
)

target_link_libraries(knee_autonomy PRIVATE
    am1_features_io
    am1_scoring
)

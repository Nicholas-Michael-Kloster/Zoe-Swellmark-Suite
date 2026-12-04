add_library(am1_features_io STATIC
    src/features/knee_features.cpp
    src/io/p_text_io.cpp
    src/io/summary_io.cpp
)

target_include_directories(am1_features_io PUBLIC
    "${CMAKE_CURRENT_SOURCE_DIR}/src"
)

target_link_libraries(am1_features_io PUBLIC
    am1_scoring
)

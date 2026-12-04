add_library(am1_web STATIC
    src/web/http_server.cpp
    src/web/api_handlers.cpp
)

target_include_directories(am1_web PUBLIC
    "${CMAKE_CURRENT_SOURCE_DIR}/src"
)

target_link_libraries(am1_web PUBLIC
    am1_features_io
    am1_scoring
)

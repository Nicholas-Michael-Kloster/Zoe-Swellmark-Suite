cmake_minimum_required(VERSION 3.16)
project(zoe_starter LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(zoe_kernel STATIC
    src/zoe_kernel.cpp
)
target_include_directories(zoe_kernel PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/src
)
target_compile_options(zoe_kernel PRIVATE
    -Wall -Wextra -Werror -O2
)

add_executable(zoe_starter
    src/main.cpp
)
target_link_libraries(zoe_starter PRIVATE zoe_kernel)
target_compile_options(zoe_starter PRIVATE
    -Wall -Wextra -Werror -O2
)

add_executable(zoe_csv_ingest
    src/zoe_csv_ingest.cpp
)
target_link_libraries(zoe_csv_ingest PRIVATE zoe_kernel)
target_compile_options(zoe_csv_ingest PRIVATE
    -Wall -Wextra -Werror -O2
)

add_executable(test_zoe_starter
    tests/test_zoe_starter.cpp
)
target_link_libraries(test_zoe_starter PRIVATE zoe_kernel)
target_compile_options(test_zoe_starter PRIVATE
    -Wall -Wextra -Werror -O2
)

enable_testing()
add_test(NAME zoe_starter_unit COMMAND test_zoe_starter)

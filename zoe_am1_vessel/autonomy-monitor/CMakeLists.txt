cmake_minimum_required(VERSION 3.16)
project(zoe_am1_autonomy_monitor VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_compile_options(-Wall -Wextra -Werror -O2)

enable_testing()

foreach(_mod IN ITEMS scoring features_io cli sim tests web daemons)
    if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/cmake/${_mod}.cmake")
        include("${CMAKE_CURRENT_SOURCE_DIR}/cmake/${_mod}.cmake")
    endif()
endforeach()

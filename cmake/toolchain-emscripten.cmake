# ==============================================================================
# CMake Toolchain для Emscripten (Web-сборка)
# ==============================================================================
# Ищет тулчейн Emscripten в окружении: EMSCRIPTEN / EMSDK, затем в системных
# местах (/usr/share/emscripten). Позволяет пресету не зависеть от пути установки.

if(NOT EMSCRIPTEN_ROOT_PATH)
    if(DEFINED ENV{EMSCRIPTEN} AND EXISTS "$ENV{EMSCRIPTEN}/cmake/Modules/Platform/Emscripten.cmake")
        set(EMSCRIPTEN_ROOT_PATH "$ENV{EMSCRIPTEN}")
    elseif(DEFINED ENV{EMSDK} AND EXISTS "$ENV{EMSDK}/upstream/emscripten/cmake/Modules/Platform/Emscripten.cmake")
        set(EMSCRIPTEN_ROOT_PATH "$ENV{EMSDK}/upstream/emscripten")
    elseif(EXISTS "/usr/share/emscripten/cmake/Modules/Platform/Emscripten.cmake")
        set(EMSCRIPTEN_ROOT_PATH "/usr/share/emscripten")
    else()
        message(FATAL_ERROR "Emscripten не найден: задайте EMSCRIPTEN или EMSDK (или установите emscripten в /usr/share/emscripten)")
    endif()
endif()

# Передаём в стандартный toolchain Emscripten, чтобы не дублировать его логику.
include("${EMSCRIPTEN_ROOT_PATH}/cmake/Modules/Platform/Emscripten.cmake")

cmake_minimum_required(VERSION 3.21)
project("leto-console" C CXX)

list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")
include(AddLetoLibrary)

add_compile_definitions(${PRESET_DEFINE_MACRO})
add_compile_definitions(${USE_SCREEN})

set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(LIB_DIR "$ENV{LETO_PATH}/Common/${CORE_BUILD_PRESET}/lib")
set(BIN_DIR "$ENV{LETO_PATH}/Common/${CORE_BUILD_PRESET}/bin")

file(GLOB CPP_COURCES 
	"Core/Src/*/*.cpp" "Core/Src/*/*.c" 
	"Core/Inc/*/*.cpp" "Core/Inc/*/*.c"
)

if ("${PRESET_DEFINE_MACRO}" STREQUAL "__STM32__")
	enable_language(ASM)

	file(GLOB HW_COURCES
		"Core/Src/*.cpp" "Core/Src/*.c"
	)

	add_executable(${PROJECT_NAME} "Core/Startup/startup_stm32f401ccux.s" "${CPP_COURCES}" "${HW_COURCES}")

	set_target_properties(${PROJECT_NAME} PROPERTIES SUFFIX ".elf")

	target_compile_definitions(${PROJECT_NAME} PRIVATE
		USE_HAL_DRIVER
		${MCU_CHIP}
	)

	# ------------------------------------------------------------------------------
	# Настройки архитектуры из .cproject (STM32F401CCUx)
	# ------------------------------------------------------------------------------
	set(OBJECT_GEN_FLAGS "-mcpu=cortex-m4 -mfpu=fpv4-sp-d16 -mfloat-abi=hard -mthumb")
	set(COMPILER_FLAGS "-ffunction-sections -fdata-sections -Wall -fstack-usage")
	# -fcyclomatic-complexity - Используется только в STM32CubeIDE

	# Флаги компиляции для C / C++ / ASM
	set(CMAKE_C_FLAGS   "${OBJECT_GEN_FLAGS} ${COMPILER_FLAGS}" CACHE INTERNAL "C Compiler Flags")
	set(CMAKE_CXX_FLAGS "${OBJECT_GEN_FLAGS} ${COMPILER_FLAGS} -fno-exceptions -fno-rtti -fno-use-cxa-atexit" CACHE INTERNAL "C++ Compiler Flags")
	set(CMAKE_ASM_FLAGS "${OBJECT_GEN_FLAGS} -x assembler-with-cpp" CACHE INTERNAL "ASM Compiler Flags")

	set(CMAKE_EXE_LINKER_FLAGS "-T${CMAKE_CURRENT_LIST_DIR}/${LINKER_SCRIPT} --specs=nano.specs -Wl,-Map=${CMAKE_PROJECT_NAME}.map -Wl,--gc-sections -mabi=aapcs -u _printf_float -Wl,--print-memory-usage" CACHE INTERNAL "Linker options")

	# ------------------------------------------------------------------------------
	# Пути к заголовочным файлам (-I)
	# ------------------------------------------------------------------------------
	target_include_directories(${PROJECT_NAME} PUBLIC
		Core/Inc
	)

	# 5. Команда для автоматической генерации файлов прошивки (.bin и .hex) после сборки ELF
    add_custom_command(TARGET ${PROJECT_NAME} POST_BUILD
		COMMAND ${CMAKE_OBJCOPY} -O ihex $<TARGET_FILE:${PROJECT_NAME}> ${CMAKE_RUNTIME_OUTPUT_DIRECTORY}/${PROJECT_NAME}.hex
		COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:${PROJECT_NAME}> ${CMAKE_RUNTIME_OUTPUT_DIRECTORY}/${PROJECT_NAME}.bin
		COMMAND ${CMAKE_SIZE} $<TARGET_FILE:${PROJECT_NAME}>
        COMMENT "Generating .hex, .bin and printing memory size..."
    )

	install(FILES 
		"${CMAKE_RUNTIME_OUTPUT_DIRECTORY}/${PROJECT_NAME}.bin"
		"${CMAKE_RUNTIME_OUTPUT_DIRECTORY}/${PROJECT_NAME}.hex"
		DESTINATION bin
		COMPONENT app
	)

else ()

	include_directories("Core/Inc")

	if (${PRESET_DEFINE_MACRO} STREQUAL "__WIN__")
		if(MSVC)
			set(CMAKE_EXE_LINKER_FLAGS "${CMAKE_EXE_LINKER_FLAGS} /ENTRY:mainCRTStartup") # /SUBSYSTEM:WINDOWS")
		endif()
		add_executable ("${PROJECT_NAME}" WIN32 "Core/Main/App.cpp" "${CPP_COURCES}")

		if (DEFINED ENV{LETO_PATH})
			target_compile_definitions(${PROJECT_NAME} PRIVATE LETOCORE_SHARED)
		endif()

	elseif (${PRESET_DEFINE_MACRO} STREQUAL "__LINUX__")

		# Unix-бэкенд обслуживает Linux, macOS (ADR 0003) и Emscripten/Web.
		add_executable ("${PROJECT_NAME}" "Core/Main/App.cpp" "${CPP_COURCES}")

		if (EMSCRIPTEN)
			# SDL2 в Emscripten — порт (-sUSE_SDL=2), внешний пакет не нужен.
			option(LETO_WEB_SINGLE_FILE "Собрать web-сборку одним .js файлом (открывается с file://)" ON)
			target_compile_options(${PROJECT_NAME} PRIVATE -sUSE_SDL=2)
			target_link_options(${PROJECT_NAME} PRIVATE -sUSE_SDL=2)
			if (LETO_WEB_SINGLE_FILE)
				target_link_options(${PROJECT_NAME} PRIVATE -sSINGLE_FILE=1)
			endif()
			add_custom_command(TARGET ${PROJECT_NAME} POST_BUILD
				COMMAND ${CMAKE_COMMAND} -E copy_if_different
					"${CMAKE_CURRENT_SOURCE_DIR}/web/index.html"
					"${CMAKE_RUNTIME_OUTPUT_DIRECTORY}/index.html"
				COMMENT "Копирование web/index.html в ${CMAKE_RUNTIME_OUTPUT_DIRECTORY}"
			)
		else()
			find_package(SDL2 REQUIRED CONFIG)
		endif()

	endif ()
		
endif ()

if(DEFINED ENV{LETO_PATH})
    message(STATUS "[${PROJECT_NAME}] Найдена переменная окружения LETO_PATH. Подключаем готовые артефакты...")

	add_custom_command(TARGET ${PROJECT_NAME} POST_BUILD
		COMMAND ${CMAKE_COMMAND} -E copy_directory
		"${CMAKE_RUNTIME_OUTPUT_DIRECTORY}"
		"$ENV{LETO_PATH}/Console/${CMAKE_PRESET_NAME}/bin/"
	)

	add_leto_library(LetoAPI COMPILE_DEFINITIONS LETOCORE_SHARED)
	add_leto_library(LetoCore COMPILE_DEFINITIONS LETOCORE_SHARED)
	add_leto_library(LetoUI COMPILE_DEFINITIONS LETO_UI_SHARED)
	
	if("${PRESET_DEFINE_MACRO}" STREQUAL "__STM32__")
        add_leto_library(LetoOS)

		target_include_directories(${PROJECT_NAME} PUBLIC
			Core/Inc
			$ENV{LETO_PATH}/LetoOS/Drivers/CMSIS/Device/ST/STM32F4xx/Include
			$ENV{LETO_PATH}/LetoOS/Drivers/CMSIS/Include
			$ENV{LETO_PATH}/LetoOS/Drivers/STM32F4xx_HAL_Driver/Inc
			$ENV{LETO_PATH}/LetoOS/Drivers/STM32F4xx_HAL_Driver/Inc/Legacy
		)
	elseif(WIN32)
        add_leto_library(LetoOS COMPILE_DEFINITIONS LETO_OS_SHARED)
    elseif(UNIX)
        add_leto_library(LetoOS INTERFACE_LINK_LIBRARIES SDL2::SDL2)
	endif()

else()
    message(STATUS "[${PROJECT_NAME}] Переменная окружения LETO_PATH не найдена. Серверная сборка через FetchContent...")

	include(FetchContent)
    FetchContent_Declare(
        LetoCore
        GIT_REPOSITORY https://github.com/leto-console/LetoCore
        GIT_TAG        main
    )
    FetchContent_MakeAvailable(LetoCore)

	FetchContent_Declare(
        LetoUI
        GIT_REPOSITORY https://github.com/leto-console/LetoUI
        GIT_TAG        main
    )
    FetchContent_MakeAvailable(LetoUI)

	FetchContent_Declare(
        LetoOS
        GIT_REPOSITORY https://github.com/leto-console/LetoOS
        GIT_TAG        main
    )
    FetchContent_MakeAvailable(LetoOS)
endif()

target_link_libraries("${PROJECT_NAME}" PUBLIC LetoOS LetoUI LetoCore LetoAPI)

install(TARGETS ${PROJECT_NAME}
    RUNTIME DESTINATION bin
    COMPONENT app
)

if (EMSCRIPTEN)
    install(FILES
        "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}/${PROJECT_NAME}.wasm"
        "${CMAKE_CURRENT_SOURCE_DIR}/web/index.html"
        DESTINATION bin
        COMPONENT app
        OPTIONAL
    )
endif()

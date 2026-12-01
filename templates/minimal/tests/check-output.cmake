if(DEFINED ARG)
    set(arguments "${ARG}")
endif()
execute_process(
    COMMAND "${APP}" ${arguments}
    RESULT_VARIABLE status
    OUTPUT_VARIABLE output
    ERROR_VARIABLE error_output
    OUTPUT_STRIP_TRAILING_WHITESPACE
)
if(NOT status STREQUAL "0")
    message(FATAL_ERROR "App exited with status ${status}: ${error_output}")
endif()
if(NOT output STREQUAL EXPECTED)
    message(FATAL_ERROR "Expected '${EXPECTED}' but got '${output}'")
endif()

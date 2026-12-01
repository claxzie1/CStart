#include "greeting.hpp"

#include <cstdlib>
#include <iostream>
#include <string_view>

int expect_greeting(std::string_view actual, std::string_view expected) {
    if (actual == expected) {
        return EXIT_SUCCESS;
    }

    std::cerr << "Expected '" << expected << "', got '" << actual << "'\n";
    return EXIT_FAILURE;
}

int main(int argc, char* argv[]) {
    const std::string_view test_case = argc == 2 ? argv[1] : "";

    if (test_case == "default") {
        return expect_greeting(make_greeting(), "Hello, World!");
    }

    if (test_case == "named") {
        return expect_greeting(make_greeting("Ada Lovelace"), "Hello, Ada Lovelace!");
    }

    if (test_case == "empty") {
        return expect_greeting(make_greeting(""), "Hello, World!");
    }

    std::cerr << "Unknown test case: " << test_case << '\n';
    return EXIT_FAILURE;
}

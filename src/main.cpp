#include "greeting.hpp"

#include <cstdlib>
#include <iostream>
#include <string_view>

int main(int argc, char* argv[]) {
    constexpr std::string_view usage = "Usage: " APP_NAME " [name]\n";

    if (argc > 2) {
        std::cerr << usage;
        return EXIT_FAILURE;
    }

    if (argc == 2 && std::string_view{argv[1]} == "--help") {
        std::cout << usage;
        return EXIT_SUCCESS;
    }

    std::cout << (argc == 2 ? make_greeting(argv[1]) : make_greeting()) << '\n';
    return EXIT_SUCCESS;
}

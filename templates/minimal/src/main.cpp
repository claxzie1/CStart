#include <iostream>
#include <string_view>

int main(int argc, char* argv[]) {
    constexpr auto usage = "Usage: @NAME@ [name]\n";
    if (argc > 2) {
        std::cerr << usage;
        return 1;
    }

    const std::string_view name = argc == 2 ? argv[1] : "";
    if (name == "--help") {
        std::cout << usage;
        return 0;
    }
    std::cout << "Hello, " << (name.empty() ? "World" : name) << "!\n";
}

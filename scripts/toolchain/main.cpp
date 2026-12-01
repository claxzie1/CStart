#include <iostream>
#include <string_view>

int main() {
    constexpr std::string_view message = "C++17 toolchain check";
    std::cout << message << '\n';
}

#include "locate.h"
#include <iostream>
#include <iterator>
#include <string>

int main(int argc, char **argv) {
    if (argc != 2 || !*argv[1]) {
        std::cerr << "Usage: audit '[S000001]' < prompt.txt\n";
        return 2;
    }
    std::string key(argv[1]);
    std::string input(std::istreambuf_iterator<char>(std::cin), {});
    size_t pos = first_match(input.data(), input.size(), key.data(), key.size());
    if (pos == input.size()) {
        std::cout << "{\"offset\":null}\n";
        return 1;
    }
    std::cout << "{\"offset\":" << pos << ",\"byte_depth\":"
              << static_cast<double>(pos) / input.size() << "}\n";
}

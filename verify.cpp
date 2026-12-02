// Exact verification of the two multiplication-table apices.
// Build: g++ -std=c++20 -O3 verify.cpp -o verify
// Run:   ./verify 11 14300
#include <algorithm>
#include <array>
#include <bit>
#include <charconv>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <string_view>
#include <utility>
#include <vector>

namespace {
constexpr int block_size = 512;

struct Result {
    int apex;
    int binary_time;
};

int read_integer(std::string_view input) {
    int value = 0;
    const auto parsed = std::from_chars(input.data(), input.data() + input.size(), value);
    return parsed.ec == std::errc{} && parsed.ptr == input.data() + input.size() ? value : 0;
}

Result reduce(std::vector<std::uint16_t> values) {
    const int size = static_cast<int>(values.size());
    std::vector<std::uint64_t> parity((size + 63) / 64 + 1);
    std::vector<unsigned char> active((size + block_size - 1) / block_size + 1);
    bool any_active = false;
    for (int i = 0; i < size; ++i) {
        parity[i / 64] |= std::uint64_t(values[i] & 1) << (i % 64);
        if (values[i] > 1) {
            active[i / block_size] = true;
            any_active = true;
        }
    }

    const auto bit = [&](int i) -> int {
        return (parity[i / 64] >> (i % 64)) & 1;
    };
    // Modulo two the apex is a sum over submasks of size - 1.
    const int mask = size - 1;
    int apex_parity = 0;
    for (int i = mask;; i = (i - 1) & mask) {
        apex_parity ^= bit(i);
        if (i == 0) break;
    }
    if (!any_active) return {apex_parity, 0};

    for (int length = size - 1; length > 0; --length) {
        const int blocks = (length + block_size - 1) / block_size;
        any_active = false;
        // The block to the right still refers to the previous row.
        for (int block = 0; block < blocks; ++block) {
            const bool self = active[block];
            const bool right = active[block + 1];
            if (!self && !right) continue;

            const int begin = block * block_size;
            const int end = std::min(begin + block_size, length);
            if (!self) {
                for (int i = begin; i < end; ++i) values[i] = bit(i);
            }
            if (end / block_size == block ? !self : !right) values[end] = bit(end);

            bool still_active = false;
            for (int i = begin; i < end; ++i) {
                const int difference = std::abs(int(values[i + 1]) - int(values[i]));
                values[i] = static_cast<std::uint16_t>(difference);
                still_active |= difference > 1;
            }
            active[block] = still_active;
            any_active |= still_active;
        }
        active[blocks] = false;
        if (!any_active) return {apex_parity, size - length};
        if (length == 1) return {values[0], -1};

        const int words = (length + 63) / 64;
        for (int i = 0; i < words; ++i) {
            parity[i] ^= (parity[i] >> 1) | (parity[i + 1] << 63);
        }
    }
    return {values[0], -1};
}
} // namespace

int main(int argc, char** argv) {
    const int first = argc == 2 || argc == 3 ? read_integer(argv[1]) : 0;
    const int last = argc == 3 ? read_integer(argv[2]) : first;
    // Keep product and gap calculations within the supplied integer types.
    if (first < 11 || last < first || last > 45000) {
        std::cerr << "Usage: verify FIRST [LAST], with 11 <= FIRST <= LAST <= 45000\n";
        return 2;
    }

    std::vector<std::uint64_t> present((std::uint64_t(last) * last + 64) / 64);
    std::cout << "N R(A) R(B) T(A) T(B)\n";
    for (int n = 1; n <= last; ++n) {
        for (int j = 1; j <= n; ++j) {
            const int product = n * j;
            present[product / 64] |= std::uint64_t{1} << (product % 64);
        }
        if (n < first) continue;

        std::array<std::vector<std::uint16_t>, 2> lists;
        int previous_product = 1;
        int previous_gap = 0;
        int side = 0;
        for (int word = 0; word <= n * n / 64; ++word) {
            for (auto bits = present[word]; bits; bits &= bits - 1) {
                const int product = 64 * word + std::countr_zero(bits);
                if (product < 2) continue;
                const int gap = product - previous_product;
                previous_product = product;
                if (gap != previous_gap) {
                    lists[side].push_back(static_cast<std::uint16_t>(gap));
                    side ^= 1;
                    previous_gap = gap;
                }
            }
        }

        const Result a = reduce(std::move(lists[0]));
        const Result b = reduce(std::move(lists[1]));
        std::cout << n << ' ' << a.apex << ' ' << b.apex << ' '
                  << a.binary_time << ' ' << b.binary_time << std::endl;
        if (a.apex > 1 || b.apex > 1) {
            std::cerr << "Counterexample at N=" << n << '\n';
            return 1;
        }
    }
}

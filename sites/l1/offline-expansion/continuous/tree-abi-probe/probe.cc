// Tiny host of the unmodified LightGBM 4.6.0 C++ Tree API.
// Only the pinned synthetic scalar-regression model is embedded.
#include <LightGBM/tree.h>
#include <cmath>
#include <cstdio>
#include <cstring>
#include "model.inc"

int main() {
    const char* cursor = model;
    const double row[] = {0., 1., 2., 3.};
    double scores[4] = {};
    int trees = 0;
    while ((cursor = std::strstr(cursor, "\nTree=")) != nullptr) {
        const char* begin = std::strchr(cursor + 1, '\n');
        if (!begin || ++trees > 5) return 2;
        ++begin;
        size_t used = 0;
        LightGBM::Tree tree(begin, &used);
        if (!used || used > std::strlen(begin)) return 3;
        for (int i = 0; i < 4; ++i) scores[i] += tree.Predict(&row[i]);
        cursor = begin + used;
    }
    if (trees != 5) return 4;
    for (double s : scores) if (!std::isfinite(s)) return 5;
    std::printf("{\"trees\":%d,\"score\":[%.17g,%.17g,%.17g,%.17g]}\n",
                trees, scores[0], scores[1], scores[2], scores[3]);
    return 0;
}

// Genuine LightGBM 4.6.0 Tree API, training-order reconstruction of a fixed reviewed dump.
// No text-model constructor, C API, training, packages, OpenMP or arbitrary guest input.
#include <LightGBM/tree.h>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <limits>

struct Split {
    int leaf, feature;
    double threshold;
    int left_count, right_count;
    double left_weight, right_weight, gain;
    bool default_left;
};

#include "fixture.h"

template <std::size_t N>
bool restore(LightGBM::Tree& tree, const Split (&splits)[N], const double (&leaves)[N + 1]) {
    for (std::size_t i = 0; i < N; ++i) {
        const auto& s = splits[i];
        // For this raw-feature inference operation, the training-only bin thresholds are unused.
        const int result = tree.Split(s.leaf, s.feature, s.feature, 0, s.threshold, 0., 0.,
            s.left_count, s.right_count, s.left_weight, s.right_weight,
            static_cast<float>(s.gain), LightGBM::MissingType::NaN, s.default_left);
        if (result != static_cast<int>(i + 1)) return false;
    }
    for (std::size_t i = 0; i <= N; ++i) tree.SetLeafOutput(static_cast<int>(i), leaves[i]);
    return true;
}

int main() {
    LightGBM::Tree a(9, false, false);
    LightGBM::Tree b(8, false, false);
    if (!restore(a, splits0, leaves0) || !restore(b, splits1, leaves1)) return 2;
    std::printf("{\"rows\":[");
    for (std::size_t i = 0; i < sizeof(query) / sizeof(query[0]); ++i) {
        const double score = a.Predict(query[i]) + b.Predict(query[i]);
        if (!std::isfinite(score)) return 3;
        std::printf("%s{\"leaf\":[%d,%d],\"score\":%.17g}", i ? "," : "",
                    a.PredictLeafIndex(query[i]), b.PredictLeafIndex(query[i]), score);
    }
    std::printf("]}\n");
    return 0;
}

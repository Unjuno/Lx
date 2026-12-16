// Bounded, file-driven WASIp1 regression smoke command using upstream C API.
#include <LightGBM/c_api.h>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <memory>
#include <vector>

namespace {
using File = std::unique_ptr<std::FILE, decltype(&std::fclose)>;
int Fail(const char* stage, bool lgbm = false) {
  std::fprintf(stderr, "%s%s%s\n", stage, lgbm ? ": " : "",
               lgbm ? LGBM_GetLastError() : "");
  return 1;
}

bool End(std::FILE* file) {
  char extra;
  return std::fscanf(file, " %c", &extra) == EOF && std::feof(file);
}

bool Predict(BoosterHandle booster, const std::vector<double>& matrix,
             int rows, int cols, int kind, std::vector<double>* out) {
  int64_t n = 0;
  if (LGBM_BoosterCalcNumPredict(booster, rows, kind, 0, -1, &n) || n < 1 ||
      n > static_cast<int64_t>(rows) * 8) return false;
  out->resize(static_cast<size_t>(n));
  int64_t written = 0;
  if (LGBM_BoosterPredictForMat(booster, matrix.data(), C_API_DTYPE_FLOAT64,
                               rows, cols, 1, kind, 0, -1, "num_threads=1",
                               &written, out->data()) || written != n) return false;
  for (double value : *out) if (!std::isfinite(value)) return false;
  return true;
}

void Vector(const std::vector<double>& values) {
  std::putchar('[');
  for (size_t i = 0; i < values.size(); ++i) std::printf("%s%.17g", i ? "," : "", values[i]);
  std::putchar(']');
}

void String(const char* values, int64_t count) {
  std::putchar('"');
  for (int64_t i = 0; i < count; ++i) {
    const unsigned char c = values[i];
    if (c == '\\' || c == '"') std::printf("\\%c", c);
    else if (c < 32 || c > 126) std::printf("\\u%04x", static_cast<unsigned>(c));
    else std::putchar(c);
  }
  std::putchar('"');
}
}  // namespace

int main() {
  File train(std::fopen("/workspace/train.tsv", "rb"), std::fclose);
  File test(std::fopen("/workspace/predict.tsv", "rb"), std::fclose);
  if (!train || !test) return Fail("missing train.tsv or predict.tsv");
  int nr = 0, nc = 0, rounds = 0, nt = 0, test_cols = 0;
  if (std::fscanf(train.get(), "%d%d%d", &nr, &nc, &rounds) != 3 ||
      nr < 4 || nr > 1024 || nc < 1 || nc > 32 || rounds < 1 || rounds > 8 ||
      std::fscanf(test.get(), "%d%d", &nt, &test_cols) != 2 ||
      nt < 1 || nt > 128 || test_cols != nc) return Fail("invalid dimensions or rounds");
  std::vector<double> x(static_cast<size_t>(nr) * nc), query(static_cast<size_t>(nt) * nc);
  std::vector<float> y(nr);
  for (int i = 0; i < nr; ++i) {
    for (int j = 0; j < nc; ++j) {
      double& v = x[i * nc + j];
      if (std::fscanf(train.get(), "%lf", &v) != 1 || !std::isfinite(v)) return Fail("invalid feature");
    }
    if (std::fscanf(train.get(), "%f", &y[i]) != 1 || !std::isfinite(y[i])) return Fail("invalid label");
  }
  for (double& v : query) {
    if (std::fscanf(test.get(), "%lf", &v) != 1 || !std::isfinite(v)) return Fail("invalid prediction feature");
  }
  if (!End(train.get()) || !End(test.get())) return Fail("unexpected trailing input");
  const char* params =
      "boosting=gbdt objective=regression metric=l2 tree_learner=serial device_type=cpu "
      "num_machines=1 num_threads=1 deterministic=true force_col_wise=true verbosity=-1 "
      "max_depth=1 num_leaves=2 min_data_in_leaf=1 min_data_in_bin=1 max_bin=255 "
      "feature_pre_filter=false learning_rate=1 boost_from_average=false";
  DatasetHandle data = nullptr;
  if (LGBM_DatasetCreateFromMat(x.data(), C_API_DTYPE_FLOAT64, nr, nc, 1, params,
                                nullptr, &data) || !data) return Fail("DatasetCreateFromMat", true);
  std::unique_ptr<void, decltype(&LGBM_DatasetFree)> ds(data, &LGBM_DatasetFree);
  if (LGBM_DatasetSetField(data, "label", y.data(), nr, C_API_DTYPE_FLOAT32))
    return Fail("DatasetSetField", true);
  BoosterHandle model = nullptr;
  if (LGBM_BoosterCreate(data, params, &model) || !model) return Fail("BoosterCreate", true);
  std::unique_ptr<void, decltype(&LGBM_BoosterFree)> owner(model, &LGBM_BoosterFree);
  for (int i = 0; i < rounds; ++i) {
    int finished = 0;
    if (LGBM_BoosterUpdateOneIter(model, &finished)) return Fail("BoosterUpdateOneIter", true);
    if (finished) break;
  }
  int trees = 0;
  if (LGBM_BoosterNumberOfTotalModel(model, &trees) || trees < 1 || trees > rounds)
    return Fail("BoosterNumberOfTotalModel", true);
  std::vector<double> scores, leaves, loaded_scores, loaded_leaves;
  if (!Predict(model, query, nt, nc, C_API_PREDICT_NORMAL, &scores) ||
      !Predict(model, query, nt, nc, C_API_PREDICT_LEAF_INDEX, &leaves))
    return Fail("BoosterPredictForMat", true);
  int64_t need = 0;
  if (LGBM_BoosterSaveModelToString(model, 0, -1, C_API_FEATURE_IMPORTANCE_GAIN,
                                   0, &need, nullptr) || need < 2 || need > 65536)
    return Fail("BoosterSaveModelToString length", true);
  std::vector<char> serialized(static_cast<size_t>(need));
  int64_t stored = 0;
  if (LGBM_BoosterSaveModelToString(model, 0, -1, C_API_FEATURE_IMPORTANCE_GAIN,
                                   need, &stored, serialized.data()) ||
      stored != need || serialized.back() != '\0') return Fail("BoosterSaveModelToString", true);
  BoosterHandle reloaded = nullptr;
  int learned = 0;
  if (LGBM_BoosterLoadModelFromString(serialized.data(), &learned, &reloaded) || !reloaded)
    return Fail("BoosterLoadModelFromString", true);
  std::unique_ptr<void, decltype(&LGBM_BoosterFree)> copy(reloaded, &LGBM_BoosterFree);
  if (!Predict(reloaded, query, nt, nc, C_API_PREDICT_NORMAL, &loaded_scores) ||
      !Predict(reloaded, query, nt, nc, C_API_PREDICT_LEAF_INDEX, &loaded_leaves) ||
      learned != trees || loaded_scores != scores || loaded_leaves != leaves)
    return Fail("model round-trip differs");
  std::printf("{\"trees\":%d,\"loaded_iterations\":%d,\"scores\":", trees, learned);
  Vector(scores);
  std::printf(",\"leaf_indices\":");
  Vector(leaves);
  std::printf(",\"model\":");
  String(serialized.data(), need - 1);
  std::puts("}");
  return std::ferror(stdout) ? 1 : 0;
}

// Bounded, file-driven WASIp1 regression smoke command using upstream C API.
#include <LightGBM/c_api.h>
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <memory>
#include <cstring>
#include <cstdlib>
#include <string>
#include <utility>
#include <vector>

namespace {
using File = std::unique_ptr<std::FILE, decltype(&std::fclose)>;
int Fail(const char* stage, bool lgbm = false) {
  std::fprintf(stderr, "%s%s%s\n", stage, lgbm ? ": " : "",
               lgbm ? LGBM_GetLastError() : "");
  return 1;
}

bool Space(int c) { return c == ' ' || c == '\n' || c == '\r' || c == '\t'; }

bool Token(std::FILE* f, char (&s)[64]) {
  int c;
  do { c = std::fgetc(f); } while (Space(c));
  size_t i = 0;
  while (c != EOF && !Space(c)) {
    if (c < 33 || c > 126 || i == sizeof(s) - 1) return false;
    s[i++] = static_cast<char>(c);
    c = std::fgetc(f);
  }
  s[i] = '\0';
  return i && !std::ferror(f);
}

bool Int(std::FILE* f, int lo, int hi, int* out) {
  char buf[64], *end;
  if (!Token(f, buf)) return false;
  errno = 0;
  const long v = std::strtol(buf, &end, 10);
  if (errno || *end || v < lo || v > hi) return false;
  *out = static_cast<int>(v);
  return true;
}

bool Real(std::FILE* f, double* out) {
  char buf[64], *end;
  if (!Token(f, buf)) return false;
  errno = 0;
  const double v = std::strtod(buf, &end);
  if (errno || *end || !std::isfinite(v)) return false;
  *out = v;
  return true;
}

bool Real(std::FILE* f, float* out) {
  char buf[64], *end;
  if (!Token(f, buf)) return false;
  errno = 0;
  const float v = std::strtof(buf, &end);
  if (errno || *end || !std::isfinite(v)) return false;
  *out = v;
  return true;
}

bool End(std::FILE* f) {
  int c;
  do { c = std::fgetc(f); } while (Space(c));
  return c == EOF && std::feof(f) && !std::ferror(f);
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

void Vector(std::string* out, const std::vector<double>& values) {
  out->push_back('[');
  for (size_t i = 0; i < values.size(); ++i) {
    char buf[64];
    std::snprintf(buf, sizeof(buf), "%s%.17g", i ? "," : "", values[i]);
    out->append(buf);
  }
  out->push_back(']');
}

void String(std::string* out, const char* values, size_t count) {
  out->push_back('"');
  for (size_t i = 0; i < count; ++i) {
    const unsigned char c = values[i];
    if (c == '\\' || c == '"') {
      out->push_back('\\');
      out->push_back(c);
    } else if (c < 32 || c > 126) {
      char buf[7];
      std::snprintf(buf, sizeof(buf), "\\u%04x", static_cast<unsigned>(c));
      out->append(buf);
    } else {
      out->push_back(c);
    }
  }
  out->push_back('"');
}
}  // namespace

int main() {
  File train(std::fopen("/work/train.tsv", "rb"), std::fclose);
  File test(std::fopen("/work/predict.tsv", "rb"), std::fclose);
  if (!train || !test) return Fail("missing train.tsv or predict.tsv");
  int nr = 0, nc = 0, rounds = 0, nt = 0, test_cols = 0;
  if (!Int(train.get(), 4, 1024, &nr) || !Int(train.get(), 1, 32, &nc) ||
      !Int(train.get(), 1, 8, &rounds) || !Int(test.get(), 1, 128, &nt) ||
      !Int(test.get(), nc, nc, &test_cols)) return Fail("invalid dimensions or rounds");
  std::vector<double> x(static_cast<size_t>(nr) * nc), query(static_cast<size_t>(nt) * nc);
  std::vector<float> y(nr);
  for (int i = 0; i < nr; ++i) {
    for (int j = 0; j < nc; ++j) {
      double& v = x[i * nc + j];
      if (!Real(train.get(), &v)) return Fail("invalid feature");
    }
    if (!Real(train.get(), &y[i])) return Fail("invalid label");
  }
  for (double& v : query) {
    if (!Real(test.get(), &v)) return Fail("invalid prediction feature");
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
  // Archived LX stdout is capped at 4,000 bytes. Never emit truncated JSON.
  std::string result = "{\"trees\":" + std::to_string(trees) +
      ",\"loaded_iterations\":" + std::to_string(learned) +
      ",\"model_bytes\":" + std::to_string(need - 1) + ",\"scores\":";
  Vector(&result, scores);
  result += ",\"leaf_indices\":";
  Vector(&result, leaves);
  std::string full = result + ",\"saved_model\":";
  String(&full, serialized.data(), static_cast<size_t>(need - 1));
  if (full.size() < 3980) {
    result = std::move(full);
  } else {
    const char* first_tree = std::strstr(serialized.data(), "Tree=0\n");
    const char* tree_end = std::strstr(serialized.data(), "end of trees");
    if (!first_tree || !tree_end || tree_end < first_tree) return Fail("missing serialized tree");
    result += ",\"saved_model\":null,\"tree_text\":";
    String(&result, first_tree, static_cast<size_t>(tree_end - first_tree));
  }
  result += '}';
  if (result.size() >= 3980) return Fail("result exceeds archived LX stdout budget");
  std::puts(result.c_str());
  return std::ferror(stdout) ? 1 : 0;
}

#include <xgboost/c_api.h>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <vector>

static void check(int status) {
  if (status != 0) throw std::runtime_error(XGBGetLastError());
}
static std::vector<float> predict(BoosterHandle booster, DMatrixHandle matrix) {
  static constexpr char config[] =
      R"({"type":0,"training":false,"iteration_begin":0,"iteration_end":0,"strict_shape":true})";
  bst_ulong const* shape;
  bst_ulong dims;
  float const* values;
  check(XGBoosterPredictFromDMatrix(booster, matrix, config, &shape, &dims, &values));
  if (dims != 2 || shape[0] != 4 || shape[1] != 1) throw std::runtime_error("unexpected shape");
  return {values, values + 4};
}
int main(int argc, char** argv) try {
  if (argc != 3) return 2;
  std::string mode = argv[1];
  if (mode != "fit" && mode != "fit-flipped" && mode != "reload" && mode != "reload-flipped") return 2;
  bool fit = mode == "fit" || mode == "fit-flipped";
  bool flipped = mode == "fit-flipped" || mode == "reload-flipped";
  float const x[] = {0, 1, 2, 3};
  float const y[] = {0, 0, 1, 1};
  float const inverse[] = {1, 1, 0, 0};
  float const* expected = flipped ? inverse : y;
  DMatrixHandle data;
  check(XGDMatrixCreateFromMat_omp(x, 4, 1, NAN, &data, 1));
  BoosterHandle booster;
  check(XGBoosterCreate(fit ? &data : nullptr, fit ? 1 : 0, &booster));
  if (fit) {
    check(XGDMatrixSetFloatInfo(data, "label", expected, 4));
    char const* params[][2] = {{"max_depth","2"},{"eta","1"},{"nthread","1"},
                              {"objective","reg:squarederror"},{"min_child_weight","0"}};
    for (auto& p : params) check(XGBoosterSetParam(booster, p[0], p[1]));
    auto before = predict(booster, data);
    for (float v : before)
      if (v != 0.5f) throw std::runtime_error("unexpected prefit baseline");
    for(int i=0; i<5; ++i) check(XGBoosterUpdateOneIter(booster, i, data));
  } else {
    std::ifstream in(argv[2], std::ios::binary | std::ios::ate);
    auto count = in.tellg();
    if (count <= 0 || count > 65536) throw std::runtime_error("invalid model length");
    std::string bytes(static_cast<std::size_t>(count), '\0');
    if (!in.seekg(0).read(bytes.data(), count)) throw std::runtime_error("read failed");
    check(XGBoosterLoadModelFromBuffer(booster, bytes.data(), bytes.size()));
  }
  auto out = predict(booster, data);
  for (std::size_t i=0; i<4; ++i)
    if (!std::isfinite(out[i]) || std::fabs(out[i] - expected[i]) > 0.003f)
      throw std::runtime_error("independent prediction bound");
  if (fit) {
    bst_ulong size;
    char const* buf;
    check(XGBoosterSaveModelToBuffer(booster, R"({"format":"ubj"})", &size, &buf));
    if (!size || size > 65536) throw std::runtime_error("invalid saved model length");
    std::ofstream dest(argv[2], std::ios::binary | std::ios::out);
    if (!dest.write(buf, size)) throw std::runtime_error("write failed");
    dest.close();
    if (!dest) throw std::runtime_error("close failed");
  }
  check(XGBoosterFree(booster));
  check(XGDMatrixFree(data));
  std::printf("[%.9g,%.9g,%.9g,%.9g]\n", out[0],out[1],out[2],out[3]);
  return 0;
} catch(std::exception const& e) {
  std::fprintf(stderr, "%s\n", e.what());
  return 1;
}

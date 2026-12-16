// LX build tool, not guest code. Report raw instruction boundaries using
// the same WABT decoder as wasm2wat, without building a full WAT syntax tree.
#include <fstream>
#include <iostream>
#include <vector>
#include "wabt/binary-reader-nop.h"

namespace {
using namespace wabt;

struct Marks final : BinaryReaderNop {
  bool active = false;
  bool locals = false;

  Result BeginFunctionBody(Index, Offset) override {
    if (active) return Result::Error;
    active = true;
    locals = false;
    return Result::Ok;
  }
  Result EndLocalDecls() override {
    if (!active || locals) return Result::Error;
    locals = true;
    std::cout << 'F' << state->offset << '\n';
    return Result::Ok;
  }
  Result OnLoopExpr(Type) override {
    if (!active || !locals) return Result::Error;
    std::cout << 'L' << state->offset << '\n';
    return Result::Ok;
  }
  Result EndFunctionBody(Index) override {
    if (!active || !locals) return Result::Error;
    active = false;
    return Result::Ok;
  }
};
}  // namespace

int main(int argc, char** argv) {
  if (argc != 2) return 1;
  std::ifstream f(argv[1], std::ios::binary | std::ios::ate);
  if (!f || f.tellg() < 8 || f.tellg() >= 33554432) return 2;
  std::vector<unsigned char> code(static_cast<size_t>(f.tellg()));
  f.seekg(0);
  if (!f.read(reinterpret_cast<char*>(code.data()), code.size())) return 3;
  wabt::ReadBinaryOptions opts;
  opts.features.EnableAll();
  Marks marks;
  if (wabt::ReadBinary(code.data(), code.size(), &marks, opts) != wabt::Result::Ok ||
      marks.active || !std::cout.flush()) return 4;
  return 0;
}

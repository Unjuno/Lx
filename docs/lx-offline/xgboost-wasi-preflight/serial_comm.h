/** WASI platform boundary for XGBoost 3.0.2; upstream Apache-2.0.
 * Do not substitute this for the network-enabled communicator on other targets.
 */
#pragma once
#ifndef __wasi__
#error "This communicator boundary is only for the single-process WASI target."
#endif
#include <cstdint>
#include <memory>
#include <string>

#include "xgboost/collective/result.h"
#include "xgboost/context.h"
#include "xgboost/logging.h"
#include "xgboost/span.h"

namespace xgboost::collective {
inline std::int32_t BootstrapNext(std::int32_t r, std::int32_t world) {
  return (r + world + 1) % world;
}
inline std::int32_t BootstrapPrev(std::int32_t r, std::int32_t world) {
  return (r + world - 1) % world;
}
class Coll;
class Channel {
 public:
  [[nodiscard]] Result SendAll(std::int8_t const*, std::size_t) {
    return Fail("WASI does not support collective transport");
  }
  [[nodiscard]] Result SendAll(common::Span<std::int8_t const> data) {
    return SendAll(data.data(), data.size_bytes());
  }
  [[nodiscard]] Result RecvAll(std::int8_t*, std::size_t) {
    return Fail("WASI does not support collective transport");
  }
  [[nodiscard]] Result RecvAll(common::Span<std::int8_t> data) {
    return RecvAll(data.data(), data.size_bytes());
  }
  [[nodiscard]] Result Block() { return Fail("WASI has no collective transport to wait on"); }
};
class Comm {
 public:
  virtual ~Comm() noexcept(false) = default;
  [[nodiscard]] std::int32_t World() const noexcept { return 1; }
  [[nodiscard]] std::int32_t Rank() const noexcept { return 0; }
  [[nodiscard]] bool IsDistributed() const noexcept { return false; }
  [[nodiscard]] bool IsFederated() const noexcept { return false; }
  [[nodiscard]] Result LogTracker(std::string message) const {
    LOG(CONSOLE) << message;
    return Success();  // Matches upstream's non-distributed local log.
  }
  [[nodiscard]] Result Shutdown() { return Success(); }  // Nothing to close at rank one.
  [[nodiscard]] Result SignalError(Result const&) {
    return Fail("WASI cannot signal a remote tracker");
  }
  [[nodiscard]] Result ProcessorName(std::string*) const {
    return Fail("WASI cannot query the distributed processor hostname");
  }
  [[nodiscard]] Result Block() const { return Fail("WASI has no collective transport to wait on"); }
  [[nodiscard]] std::shared_ptr<Channel> Chan(std::int32_t) const {
    LOG(FATAL) << "WASI does not support collective transport";
    return nullptr;
  }
};
class HostComm : public Comm {
 public:
  [[nodiscard]] Comm* MakeCUDAVar(Context const*, std::shared_ptr<Coll>) const {
    LOG(FATAL) << "WASI does not support CUDA collectives";
    return nullptr;
  }
};
enum class Op { kMax = 0, kMin = 1, kSum = 2, kBitwiseAND = 3, kBitwiseOR = 4, kBitwiseXOR = 5 };
}  // namespace xgboost::collective

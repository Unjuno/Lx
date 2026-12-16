// LX WASIp1 single-machine boundary. Uses the upstream Network declaration;
// does not implement or emulate distributed training. No math is changed.
#include <LightGBM/network.h>

#if !defined(__wasi__) || defined(_OPENMP) || defined(USE_SOCKET) || defined(USE_MPI)
#error "This adapter is only for single-machine serial WASI"
#endif

namespace LightGBM {
THREAD_LOCAL int Network::num_machines_ = 1;
THREAD_LOCAL int Network::rank_ = 0;

static void RejectDistributed() {
  Log::Fatal("LX LightGBM supports one machine and no network collectives");
}

int Network::num_machines() { return num_machines_; }
int Network::rank() { return rank_; }
void Network::Init(Config config) {
  if (config.num_machines != 1) RejectDistributed();
}
void Network::Init(int machines, int rank, ReduceScatterFunction reduce, AllgatherFunction gather) {
  if (machines != 1 || rank != 0 || reduce || gather) RejectDistributed();
}
void Network::Dispose() {}
void Network::Allreduce(char*, comm_size_t, int, char*, const ReduceFunction&) {
  RejectDistributed();
}
void Network::AllreduceByAllGather(char*, comm_size_t, int, char*, const ReduceFunction&) {
  RejectDistributed();
}
void Network::Allgather(char*, comm_size_t, char*) { RejectDistributed(); }
void Network::Allgather(char*, const comm_size_t*, const comm_size_t*, char*, comm_size_t) {
  RejectDistributed();
}
void Network::ReduceScatter(char*, comm_size_t, int, const comm_size_t*, const comm_size_t*,
                            char*, comm_size_t, const ReduceFunction&) {
  RejectDistributed();
}
}  // namespace LightGBM

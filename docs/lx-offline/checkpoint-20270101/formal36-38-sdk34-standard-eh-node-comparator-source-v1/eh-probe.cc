// Standalone EH feature diagnostic only; never a scientific fixture.
#include <cstdio>
#include <cstdlib>
#include <cstring>

extern "C" int lx_eh_probe_mix(int);
static int event_count = 0;
static int events[8] = {};

static void record(int id) noexcept {
    if (event_count >= 8) std::abort();
    events[event_count++] = id;
}

struct Guard {
    int id;
    ~Guard() noexcept { record(id); }
};
struct ProbeError { int code; };

static int leaf(bool should_throw) {
    Guard guard{1};
    const int v = lx_eh_probe_mix(should_throw ? 7 : 4);
    if (should_throw) throw ProbeError{v};
    return v;
}
static int middle(bool should_throw) {
    Guard guard{2};
    try {
        return leaf(should_throw);
    } catch (const ProbeError& error) {
        if (error.code != 8) std::exit(23);
        record(3);
        throw;
    }
}

int main(int argc, char** argv) {
    if (argc == 2 && std::strcmp(argv[1], "uncaught") == 0) {
        std::puts("LX_EH_PROBE_NEGATIVE_BEGIN");
        std::fflush(stdout);
        (void)middle(true);
        return 99;  // diagnostic H: expected exception must not return normally
    }
    if (argc != 1) return 4;
    event_count = 0;
    if (middle(false) != 5 || event_count != 2 ||
        events[0] != 1 || events[1] != 2) return 10;
    event_count = 0;
    bool caught = false;
    try {
        (void)middle(true);
        return 11;
    } catch (const long&) {
        return 12;
    } catch (const ProbeError& error) {
        if (error.code != 8) return 13;
        caught = true;
    } catch (...) {
        return 14;
    }
    if (!caught || event_count != 3 ||
        events[0] != 1 || events[1] != 3 ||
        events[2] != 2) return 15;
    std::puts("LX_EH_PROBE_GO normal=5 catch=8 destructors=1,3,2");
    return 0;
}

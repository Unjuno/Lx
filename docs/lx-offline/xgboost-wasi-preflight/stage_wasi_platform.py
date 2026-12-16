"""Apply exact platform-only deltas to a disposable WASI source copy."""
import hashlib
from pathlib import Path
import sys

PINS = {
    "include/xgboost/span.h": "6692d2f68b734b68f7545fbfa00f285ba6147748",
    "src/common/io.cc": "1884f478ac7e7a0c40e7b94edf3d601b03fa26f5",
    "src/common/threadpool.h": "7b56f076955300b0a7586b480db60015a7465524",
    "dmlc-core/include/dmlc/filesystem.h": "e1c1736662e00ee309d4136d1db191a0d10fef1b",
    "dmlc-core/src/data/text_parser.h": "a35513ec49bd587db1173ffbff677eeb0560686d",
}

def replace_once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f"expected exactly one match: {old!r}")
    return s.replace(old, new, 1)

def between(s, first, last, replacement):
    a = s.index(first)
    b = s.index(last, a + len(first))
    return s[:a] + replacement + s[b:]

def span(s):
    return replace_once(s, "#include <cstdio>\n", "#include <cstdio>\n#include <exception>  // std::terminate\n")


def io(s):
    s = replace_once(s, "#if defined(__unix__) || defined(__APPLE__)\n",
                     "#if !defined(__wasi__) && (defined(__unix__) || defined(__APPLE__))\n") if s.count("#if defined(__unix__) || defined(__APPLE__)\n")==1 else s.replace("#if defined(__unix__) || defined(__APPLE__)\n", "#if !defined(__wasi__) && (defined(__unix__) || defined(__APPLE__))\n")
    inc = '#include "xgboost/collective/socket.h"  // for LastError'
    s = replace_once(s, inc, "#if !defined(__wasi__)\n" + inc + "\n#endif")
    s = between(s, "// Get system alignment", "\nauto SystemErrorMsg()", "#if !defined(__wasi__)\n" + s[s.index("// Get system alignment"):s.index("\nauto SystemErrorMsg()")] + "\n#endif\n")
    s = replace_once(s, "  std::int32_t errsv = system::LastError();",
                     "#if defined(__wasi__)\n  std::int32_t errsv = errno;\n#else\n  std::int32_t errsv = system::LastError();\n#endif")
    a = "MMAPFile* detail::OpenMmap("
    b = "\nMmapResource::MmapResource("
    fallback = """#if defined(__wasi__)
MMAPFile* detail::OpenMmap(std::string, std::size_t, std::size_t) {
  LOG(FATAL) << "External-memory mmap is not supported by the LX WASI build";
  return nullptr;
}
void detail::CloseMmap(MMAPFile* handle) { delete handle; }
#else
"""
    s = between(s, a, b, fallback+s[s.index(a):s.index(b)]+"\n#endif\n")
    return replace_once(s, "#if defined(xgboost_IS_WIN) || defined(__i386__)",
                        "#if defined(__wasi__) || defined(xgboost_IS_WIN) || defined(__i386__)")

def threadpool(s):
    a = "class ThreadPool {"
    b = "}  // namespace xgboost::common"
    fallback = """#if defined(__wasi__)
class ThreadPool {
 public:
  template <typename InitFn>
  explicit ThreadPool(StringView, std::int32_t, InitFn&&) {
    LOG(FATAL) << "External-memory background workers are not supported by the LX WASI build";
  }
  template <typename Fn, typename R = std::invoke_result_t<Fn>>
  std::future<R> Submit(Fn&&) {
    LOG(FATAL) << "External-memory background workers are not supported by the LX WASI build";
    return {};
  }
  [[nodiscard]] std::int32_t NumWorkers() const {
    LOG(FATAL) << "External-memory background workers are not supported by the LX WASI build";
    return 0;
  }
};
#else
"""
    return between(s, a, b, fallback+s[s.index(a):s.index(b)]+"#endif\n")

def filesystem(s):
    # This SDK deliberately has no temporary-directory API. Never create a fake
    # directory or expose path_create_directory to satisfy an unused helper.
    return replace_once(s, "#else  // _WIN32\n    std::string tmproot;",
        '#elif defined(__wasi__)\n'
        '    LOG(FATAL) << "TemporaryDirectory is not supported by the LX WASI build";\n'
        '#else  // _WIN32\n    std::string tmproot;')


def parser(s):
    # No partition or parsing algorithm changes: invoke each upstream partition inline.
    s = replace_once(s, "  std::vector<std::thread> threads;", "#if DMLC_ENABLE_STD_THREAD\n  std::vector<std::thread> threads;\n#endif")
    s = replace_once(s, "    threads.push_back(std::thread([&chunk, head, data, nthread, tid, this] {",
                     "    auto parse_partition = [&chunk, head, data, nthread, tid, this] {")
    return replace_once(s, """    }));
  }
  for (int i = 0; i < nthread; ++i) {
    threads[i].join();
  }
""", """    };
#if DMLC_ENABLE_STD_THREAD
    threads.emplace_back(parse_partition);
#else
    parse_partition();
#endif
  }
#if DMLC_ENABLE_STD_THREAD
  for (int i = 0; i < nthread; ++i) {
    threads[i].join();
  }
#endif
""")

if __name__ == "__main__":
    root = Path(sys.argv[1])
    adapters = (span, io, threadpool, filesystem, parser)
    staged = []
    for (path, expected), fn in zip(PINS.items(), adapters, strict=True):
        where = root / path
        raw = where.read_bytes()
        digest = hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        if digest != expected:
            raise SystemExit(f"unexpected platform source: {path}")
        staged.append((where, fn(raw.decode("utf-8"))))
    for where, updated in staged:
        where.write_text(updated, encoding="utf-8")
        print(where.relative_to(root), hashlib.sha256(updated.encode()).hexdigest())

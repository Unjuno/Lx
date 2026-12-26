#!/usr/bin/env python3
"""Prepare the exact Pandas 2.2.3 khash ownership overlay; no compile or install."""
import argparse
import hashlib
import json
import os
import stat
from pathlib import Path

STOCK_COMMIT = "0691c5cf90477d3503834d983f69350f250a6ff7"
HEADER = ("pandas", "_libs", "include", "pandas", "vendored", "klib", "khash_python.h")
STOCK_PIN = (13318, "727209adb2370bb68969650a70abbb99366bec41c403f84658d8aa3376947b80",
             "5a933b45d9e211c5e4ceb02570576e077944ac8c")
DERIVATIVE_PIN = (13346, "e0e285edce3d14f641896ec24ba99c56800c0059e6fad4158664c7fd75acf255",
                  "d75851914e559adaa546ed9bae1491e3af7cd7db")
ANCHORS = (
    b"void *traced_malloc(size_t size) {",
    b"void *traced_calloc(size_t num, size_t size) {",
    b"void *traced_realloc(void *old_ptr, size_t size) {",
    b"void traced_free(void *ptr) {",
)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(data):
    require(isinstance(data, bytes), "expected bytes")
    blob = b"blob " + str(len(data)).encode("ascii") + b"\0" + data
    return len(data), hashlib.sha256(data).hexdigest(), hashlib.sha1(blob).hexdigest()


def _rewrite(data, reverse=False):
    for anchor in ANCHORS:
        old, new = anchor, b"static " + anchor
        if reverse:
            old, new = new, old
        old, new = b"\n" + old + b"\n", b"\n" + new + b"\n"
        require(data.count(old) == 1, "expected exactly one complete definition line")
        data = data.replace(old, new, 1)
    return data


def derive_header(data):
    """Fail closed unless the entire unmodified upstream blob matches the pin."""
    require(pin(data) == STOCK_PIN, "not the pinned original khash_python.h")
    result = _rewrite(data)
    require(pin(result) == DERIVATIVE_PIN, "unexpected derivative")
    require(_rewrite(result, reverse=True) == data, "inverse changed stock bytes")
    return result


def recover_stock(data):
    """Verify the derivative pin and recover exactly the original bytes in memory."""
    require(pin(data) == DERIVATIVE_PIN, "not the pinned derivative khash_python.h")
    recovered = _rewrite(data, reverse=True)
    require(pin(recovered) == STOCK_PIN, "unexpected inverse")
    require(_rewrite(recovered) == data, "forward inverse changed derivative bytes")
    return recovered


def _stamp(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def _posix_flags():
    required = ("O_DIRECTORY", "O_NOFOLLOW", "O_NONBLOCK", "O_CLOEXEC")
    require(all(hasattr(os, x) for x in required), "safe POSIX file flags are required")
    require(os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd
            and os.mkdir in os.supports_dir_fd, "directory-fd operations are required")
    return (os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
            os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)


def _canonical_dir(path):
    text = os.path.abspath(os.fspath(path))
    require(os.path.realpath(text, strict=True) == text, "directory is not a canonical path")
    require(stat.S_ISDIR(os.lstat(text).st_mode), "not a regular directory")
    return text


def _read_size(fd, size):
    out = bytearray()
    while len(out) < size:
        chunk = os.read(fd, min(65536, size - len(out)))
        require(chunk, "short read")
        out.extend(chunk)
    require(os.read(fd, 1) == b"", "unexpected bytes after exact file size")
    return bytes(out)


def read_stock(stock_root):
    """One bounded read of the official header in an existing checkout."""
    directory_flag, file_flag = _posix_flags()
    root = _canonical_dir(stock_root)
    fds, checks = [], []
    try:
        fd = os.open(root, directory_flag)
        fds.append(fd)
        require(_stamp(os.fstat(fd)) == _stamp(os.lstat(root)), "stock root changed")
        root_stamp = _stamp(os.fstat(fd))
        for name in HEADER[:-1]:
            child = os.open(name, directory_flag, dir_fd=fd)
            fds.append(child)
            stamp = _stamp(os.fstat(child))
            require(stamp == _stamp(os.stat(name, dir_fd=fd, follow_symlinks=False)),
                    "stock directory changed")
            checks.append((fd, name, child, stamp))
            fd = child
        leaf = os.open(HEADER[-1], file_flag, dir_fd=fd)
        fds.append(leaf)
        st = os.fstat(leaf)
        leaf_stamp = _stamp(st)
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size == STOCK_PIN[0],
                "unexpected stock file type, alias count or size")
        require(leaf_stamp == _stamp(os.stat(HEADER[-1], dir_fd=fd, follow_symlinks=False)),
                "stock leaf changed")
        data = _read_size(leaf, STOCK_PIN[0])
        require(pin(data) == STOCK_PIN, "not the pinned original khash_python.h")
        require(leaf_stamp == _stamp(os.fstat(leaf)) ==
                _stamp(os.stat(HEADER[-1], dir_fd=fd, follow_symlinks=False)),
                "stock leaf changed during read")
        for parent, name, child, stamp in checks:
            require(stamp == _stamp(os.fstat(child)) ==
                    _stamp(os.stat(name, dir_fd=parent, follow_symlinks=False)),
                    "stock directory changed during read")
        require(root_stamp == _stamp(os.fstat(fds[0])) == _stamp(os.lstat(root)),
                "stock root changed during read")
        return data
    finally:
        for fd in reversed(fds):
            os.close(fd)


def _overlay_location(stock_root, overlay_root):
    source = _canonical_dir(stock_root)
    destination = os.path.abspath(os.fspath(overlay_root))
    parent, leaf = os.path.split(destination)
    require(leaf and leaf not in (".", ".."), "require a new overlay root")
    parent = _canonical_dir(parent)
    require(os.path.commonpath((source, destination)) not in (source, destination),
            "overlay must be outside the original stock tree")
    require(destination == os.path.join(parent, leaf), "noncanonical overlay root")
    return parent, leaf, destination


def write_verified_overlay(stock_root, overlay_root, derivative):
    """Write one exact derivative into a fresh, separate root; never overwrite."""
    require(pin(derivative) == DERIVATIVE_PIN, "not the pinned derivative")
    require(pin(recover_stock(derivative)) == STOCK_PIN, "inverse failed")
    directory_flag, _ = _posix_flags()
    parent, leaf, destination = _overlay_location(stock_root, overlay_root)
    fds, checks = [], []
    try:
        fd = os.open(parent, directory_flag)
        fds.append(fd)
        p0 = os.fstat(fd)
        p1 = os.lstat(parent)
        require((p0.st_dev, p0.st_ino) == (p1.st_dev, p1.st_ino), "overlay parent changed")
        # mkdir is exclusive; even an existing empty directory is refused.
        os.mkdir(leaf, 0o700, dir_fd=fd)
        child = os.open(leaf, directory_flag, dir_fd=fd)
        fds.append(child)
        checks.append((fd, leaf, child))
        fd = child
        for name in HEADER[:-1]:
            os.mkdir(name, 0o700, dir_fd=fd)
            child = os.open(name, directory_flag, dir_fd=fd)
            fds.append(child)
            checks.append((fd, name, child))
            fd = child
        out = os.open(HEADER[-1], os.O_RDWR | os.O_CREAT | os.O_EXCL |
                      os.O_NOFOLLOW | os.O_CLOEXEC, 0o444, dir_fd=fd)
        fds.append(out)
        offset = 0
        while offset < len(derivative):
            n = os.write(out, memoryview(derivative)[offset:])
            require(n > 0, "short write")
            offset += n
        os.fsync(out)
        st = os.fstat(out)
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size == DERIVATIVE_PIN[0]
                and stat.S_IMODE(st.st_mode) & 0o222 == 0
                and stat.S_IMODE(st.st_mode) & 0o400 != 0,
                "unexpected derivative file")
        leaf_stamp = _stamp(st)
        os.lseek(out, 0, os.SEEK_SET)
        require(_read_size(out, DERIVATIVE_PIN[0]) == derivative, "write readback mismatch")
        require(leaf_stamp == _stamp(os.fstat(out)) ==
                _stamp(os.stat(HEADER[-1], dir_fd=fd, follow_symlinks=False)),
                "output leaf changed")
        for pfd, name, cfd in reversed(checks):
            cstat = os.fstat(cfd)
            require(_stamp(cstat) == _stamp(os.stat(name, dir_fd=pfd, follow_symlinks=False)),
                    "output directory changed")
        # Verify each newly made directory contains only its fixed next entry.
        for i, (_, _, cfd) in enumerate(checks):
            expected = HEADER[i] if i < len(HEADER) - 1 else HEADER[-1]
            with os.scandir(cfd) as items:
                first = next(items, None)
                require(first is not None and first.name == expected and next(items, None) is None,
                        "unexpected output namespace")
        p2 = os.lstat(parent)
        require((p0.st_dev, p0.st_ino) == (p2.st_dev, p2.st_ino), "overlay parent changed")
        for _, _, cfd in reversed(checks):
            os.fsync(cfd)
        os.fsync(fds[0])
        return Path(destination).joinpath(*HEADER)
    finally:
        # Do not remove a partial output or retry over it.
        for fd in reversed(fds):
            os.close(fd)


def prepare_overlay(stock_root, overlay_root):
    # Refuse overlapping destination before reading any source.
    _, _, destination = _overlay_location(stock_root, overlay_root)
    try:
        os.lstat(destination)
    except FileNotFoundError:
        pass
    else:
        raise FileExistsError(destination)
    data = read_stock(stock_root)
    return write_verified_overlay(stock_root, overlay_root, derive_header(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    check = modes.add_parser("check", help="verify official header and derivative in memory")
    check.add_argument("stock_root")
    build = modes.add_parser("build", help="write exact header to a new, separate overlay")
    build.add_argument("stock_root")
    build.add_argument("overlay_root")
    args = parser.parse_args()
    if args.mode == "check":
        derive_header(read_stock(args.stock_root))
    else:
        prepare_overlay(args.stock_root, args.overlay_root)
    print(json.dumps({"source": STOCK_PIN, "derivative": DERIVATIVE_PIN,
                      "changedDefinitions": len(ANCHORS), "inverseExact": True,
                      "wroteOverlay": args.mode == "build",
                      "compile": 0, "link": 0, "guest": 0}, sort_keys=True))


if __name__ == "__main__":
    main()

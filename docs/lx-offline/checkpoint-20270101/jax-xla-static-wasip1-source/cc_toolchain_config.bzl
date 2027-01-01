"""Static-only source candidate for Bazel 7.4.1, verified SDK34 p1.
No legacy Linux feature injection. Actual aquery must prove every generated
action/tool/flag and reject any unmodeled action or link input before execution.
EH options are conditional on the separately proven actual runner capability.
"""
load("@bazel_tools//tools/build_defs/cc:action_names.bzl", "ACTION_NAMES")
load("@bazel_tools//tools/cpp:cc_toolchain_config_lib.bzl",
     "action_config", "feature", "flag_group", "flag_set", "tool",
     "tool_path", "variable_with_value")

C = [ACTION_NAMES.c_compile, ACTION_NAMES.assemble, ACTION_NAMES.preprocess_assemble]
CXX = [ACTION_NAMES.cpp_compile, ACTION_NAMES.linkstamp_compile]
COMPILE = C + CXX
LINK = [ACTION_NAMES.cpp_link_executable]
ARCHIVE = [ACTION_NAMES.cpp_link_static_library]

def _flags(name, actions, groups, enabled = True):
    return feature(
        name = name,
        enabled = enabled,
        flag_sets = [flag_set(actions = actions, flag_groups = groups)],
    )

def _repeat(var, args):
    return flag_group(
        iterate_over = var,
        expand_if_available = var,
        flags = args,
    )

def _kind(name):
    return variable_with_value(name = "libraries_to_link.type", value = name)

def _objects():
    # Stock no-start/end-lib selected route; object_file_group still occurs
    # for direct tree artifacts. Flatten only such actual direct objects.
    return [
        flag_group(
            expand_if_equal = _kind("object_file"),
            flags = ["%{libraries_to_link.name}"],
        ),
        flag_group(
            expand_if_equal = _kind("object_file_group"),
            iterate_over = "libraries_to_link.object_files",
            flags = ["%{libraries_to_link.object_files}"],
        ),
    ]

def _impl(ctx):
    if ctx.attr.eh_capability_receipt_verified != True:
        fail("selected static source toolchain requires actual approved EH capability evidence")
    common_actions = [
        action_config(action_name = a, enabled = True,
                      tools = [tool(path = ctx.attr.clang)]) for a in C
    ] + [
        action_config(action_name = a, enabled = True,
                      tools = [tool(path = ctx.attr.clangxx)]) for a in CXX
    ] + [
        action_config(action_name = ACTION_NAMES.cpp_link_executable,
                      enabled = True, tools = [tool(path = ctx.attr.clangxx)]),
        action_config(action_name = ACTION_NAMES.cpp_link_static_library,
                      enabled = True, tools = [tool(path = ctx.attr.ar)]),
    ]
    features = [
        feature(name = "no_legacy_features", enabled = True),
        feature(name = "no_stripping", enabled = True),
        # Bazel stock no-start/end-lib; no supports_dynamic_linker,
        # supports_pic, supports_start_end_lib, module or LTO declarations.
        _flags("lx_target_compile", COMPILE, [
            flag_group(flags = ["--target=wasm32-wasip1", "--sysroot=" + ctx.attr.sysroot]),
        ]),
        _flags("lx_target_cpp", CXX, [
            flag_group(flags = [
                "-std=c++17", "-fwasm-exceptions", "-mllvm",
                "-wasm-use-legacy-eh=false",
            ]),
        ]),
        _flags("opt", COMPILE, [flag_group(flags = ["-O2", "-DNDEBUG"])], enabled = False),
        _flags("dbg", COMPILE, [flag_group(flags = ["-g"])], enabled = False),
        _flags("compiler_input_flags", COMPILE, [
            flag_group(flags = ["-c", "%{source_file}"], expand_if_available = "source_file"),
        ]),
        _flags("compiler_output_flags", COMPILE, [
            flag_group(flags = ["-o", "%{output_file}"], expand_if_available = "output_file"),
        ]),
        _flags("dependency_file", COMPILE, [
            flag_group(flags = ["-MD", "-MF", "%{dependency_file}"], expand_if_available = "dependency_file"),
        ]),
        _flags("preprocessor_defines", COMPILE, [
            _repeat("preprocessor_defines", ["-D%{preprocessor_defines}"]),
        ]),
        _flags("includes", COMPILE, [_repeat("includes", ["-include", "%{includes}"])]),
        _flags("include_paths", COMPILE, [
            _repeat("quote_include_paths", ["-iquote", "%{quote_include_paths}"]),
            _repeat("include_paths", ["-I", "%{include_paths}"]),
            _repeat("system_include_paths", ["-isystem", "%{system_include_paths}"]),
            _repeat("external_include_paths", ["-isystem", "%{external_include_paths}"]),
        ]),
        _flags("user_compile_flags", COMPILE, [_repeat("user_compile_flags", ["%{user_compile_flags}"])]),
        _flags("lx_target_link", LINK, [
            flag_group(flags = [
                "--target=wasm32-wasip1", "--sysroot=" + ctx.attr.sysroot,
                "-fwasm-exceptions", "-Wl,--fatal-warnings", "-Wl,--gc-sections",
            ]),
        ]),
        _flags("output_execpath_flags", LINK, [
            flag_group(flags = ["-o", "%{output_execpath}"], expand_if_available = "output_execpath"),
        ]),
        _flags("library_search_directories", LINK, [
            _repeat("library_search_directories", ["-L%{library_search_directories}"]),
        ]),
        _flags("linkstamps", LINK, [_repeat("linkstamp_paths", ["%{linkstamp_paths}"])]),
        _flags("libraries_to_link", LINK, [
            flag_group(
                iterate_over = "libraries_to_link",
                expand_if_available = "libraries_to_link",
                flag_groups = [
                    flag_group(flags = ["-Wl,--whole-archive"],
                               expand_if_true = "libraries_to_link.is_whole_archive"),
                ] + _objects() + [
                    flag_group(expand_if_equal = _kind("static_library"),
                               flags = ["%{libraries_to_link.name}"]),
                    flag_group(flags = ["-Wl,--no-whole-archive"],
                               expand_if_true = "libraries_to_link.is_whole_archive"),
                ],
            ),
        ]),
        _flags("user_link_flags", LINK, [_repeat("user_link_flags", ["%{user_link_flags}"])]),
        _flags("default_link_libs", LINK, [flag_group(flags = ["-lunwind"])]),
        _flags("lx_same_link_proof", LINK, [
            flag_group(flags = [
                "-Wl,-Map=%{output_execpath}.map",
                "-Wl,--why-extract=%{output_execpath}.why-extract",
                "-Wl,--print-gc-sections",
            ], expand_if_available = "output_execpath"),
        ]),
        _flags("archiver_flags", ARCHIVE, [
            flag_group(flags = ["rcsD", "%{output_execpath}"], expand_if_available = "output_execpath"),
            flag_group(iterate_over = "libraries_to_link",
                       expand_if_available = "libraries_to_link",
                       flag_groups = _objects()),
        ]),
        feature(name = "archive_param_file", enabled = True),
        _flags("linker_param_file", LINK + ARCHIVE, [
            flag_group(expand_if_available = "linker_param_file", flags = ["@%{linker_param_file}"]),
        ]),
    ]
    return cc_common.create_cc_toolchain_config_info(
        ctx = ctx,
        features = features,
        action_configs = common_actions,
        cxx_builtin_include_directories = ctx.attr.include_dirs,
        toolchain_identifier = "lx-wasi-sdk34-p1-static",
        host_system_name = "linux-x86_64",
        target_system_name = "wasm32-wasip1",
        target_cpu = "wasm32",
        target_libc = "wasi-libc",
        compiler = "clang",
        abi_version = "wasm32-wasip1",
        abi_libc_version = "sdk34",
        builtin_sysroot = ctx.attr.sysroot,
        tool_paths = [
            tool_path(name = "gcc", path = ctx.attr.clang),
            tool_path(name = "cpp", path = ctx.attr.clangxx),
            tool_path(name = "ld", path = ctx.attr.ld),
            tool_path(name = "ar", path = ctx.attr.ar),
            tool_path(name = "nm", path = ctx.attr.nm),
            tool_path(name = "objdump", path = ctx.attr.objdump),
            tool_path(name = "strip", path = ctx.attr.strip),
        ],
    )

lx_wasip1_config = rule(
    implementation = _impl,
    attrs = {
        "clang": attr.string(mandatory = True),
        "clangxx": attr.string(mandatory = True),
        "ld": attr.string(mandatory = True),
        "ar": attr.string(mandatory = True),
        "nm": attr.string(mandatory = True),
        "objdump": attr.string(mandatory = True),
        "strip": attr.string(mandatory = True),
        "sysroot": attr.string(mandatory = True),
        "include_dirs": attr.string_list(mandatory = True),
        "eh_capability_receipt_verified": attr.bool(default = False),
    },
    provides = [CcToolchainConfigInfo],
)

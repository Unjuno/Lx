# zlib 1.3.1 WASIp1 static-only and Arrow 20 canonical Boost 1.81.0 source candidates

This inert source-only checkpoint preserves two independently assessed, reversible, default-preserving source changes for the selected genuine Arrow WASIp1 static provider build. Neither derivative is represented here as executed, configured, natively installed, finally linked or scientifically accepted. No generated binary, actual build receipt, private source material, workflow, or production change is included.

## Public upstream and rights

- Genuine [zlib 1.3.1 source tag](https://github.com/madler/zlib/tree/v1.3.1) and [stock CMakeLists.txt](https://github.com/madler/zlib/blob/v1.3.1/CMakeLists.txt). The exact previously admitted official source archive was [`zlib-1.3.1.tar.gz`](https://zlib.net/fossils/zlib-1.3.1.tar.gz), 1,512,791 bytes, SHA-256 `9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23`. The official [zlib 1.3.1 release](https://github.com/madler/zlib/releases/tag/v1.3.1) separately lists the [same-named archive](https://github.com/madler/zlib/releases/download/v1.3.1/zlib-1.3.1.tar.gz) with the expected size; publisher release asset metadata provides no digest, so verify the exact entire body against the admitted source pin if that source is selected. This checkpoint supplies no archive body.
- Exact official Apache Arrow 20 [commit `3ad0370a04ccdae638755b94c3c31c8760a11193`](https://github.com/apache/arrow/tree/3ad0370a04ccdae638755b94c3c31c8760a11193), stock [`cpp/cmake_modules/ThirdpartyToolchain.cmake`](https://github.com/apache/arrow/blob/3ad0370a04ccdae638755b94c3c31c8760a11193/cpp/cmake_modules/ThirdpartyToolchain.cmake), [`cpp/thirdparty/versions.txt`](https://github.com/apache/arrow/blob/3ad0370a04ccdae638755b94c3c31c8760a11193/cpp/thirdparty/versions.txt), and [`cpp/build-support/trim-boost.sh`](https://github.com/apache/arrow/blob/3ad0370a04ccdae638755b94c3c31c8760a11193/cpp/build-support/trim-boost.sh).
- Genuine [WASI SDK 34](https://github.com/WebAssembly/wasi-sdk/tree/5a0bf653a1a06e1c18867567c5937006d3394a69) and [stock Arrow scalar configuration](../formal36-38-arrow20-wasip1-scalar-architecture-source-v1/README.md). Preserve the prior authenticated source/configuration/toolchain.
- Retain the exact Apache Arrow upstream [profile-LICENSE.txt](../../../../sites/l1/gpt-sites-runtime/recipes/arrow/profile-LICENSE.txt) and [profile-NOTICE.txt](../../../../sites/l1/gpt-sites-runtime/recipes/arrow/profile-NOTICE.txt) (Git blobs `7d5de9e3bfeb7d25621faf43daabe2efd4ed25af` and `2089c6fb20358ccf5e3a58ea27a234555b923f6b`). Boost source is not redistributed here; retain the original [Boost Software License 1.0](https://www.boost.org/LICENSE_1_0.txt) and original notices when admitting genuine Boost source. The two patches are expressly marked as source modifications, not original upstream files.

The zlib modification preserves the original upstream notice. The exact same-version official [zlib 1.3.1 zlib.h license notice](https://github.com/madler/zlib/blob/v1.3.1/zlib.h#L4-L23), Git blob `8d4b932eaf6a0fbb8133b3ab49ba5ef587059fa0`, is reproduced below. It is not the later-version notice previously retained elsewhere in this repository.

```text
  Copyright (C) 1995-2024 Jean-loup Gailly and Mark Adler

  This software is provided 'as-is', without any express or implied
  warranty.  In no event will the authors be held liable for any damages
  arising from the use of this software.

  Permission is granted to anyone to use this software for any purpose,
  including commercial applications, and to alter it and redistribute it
  freely, subject to the following restrictions:

  1. The origin of this software must not be misrepresented; you must not
     claim that you wrote the original software. If you use this software
     in a product, an acknowledgment in the product documentation would be
     appreciated but is not required.
  2. Altered source versions must be plainly marked as such, and must not be
     misrepresented as being the original software.
  3. This notice may not be removed or altered from any source distribution.

  Jean-loup Gailly        Mark Adler
  jloup@gzip.org          madler@alumni.caltech.edu
```

## Exact public source/patch pins

| Stock or derived source, or patch | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| Stock zlib 1.3.1 `CMakeLists.txt` | 7649 | `ab5f3afca6fe38983dc30a28da4877706e3a690a564eda3d4929fff39dab190e` | `15ceebe787e7d942f7d5ab379453f2aa47734303` |
| Patched zlib 1.3.1 `CMakeLists.txt` | 8496 | `b486f6163ec287508ffac6a89d2251fd7e750a87b3be593c463b300015a215b4` | `6f65fa5c1b88385e6722e8933119ad968da92577` |
| zlib forward | 2293 | `ec7663eaf6f285701fb186d90722ca3604e92aacee1b9f89adac4155b385014a` | `f71ea0545bc1f5d7f8e79c823eeaa3fe76f525c9` |
| zlib inverse | 2293 | `7885d879ab5fc4f8d41640c2fcc135f86be9d15a4247aa924fcf959c81b06a4a` | `855d9bc9875bd269faede7df429bb169c69ca7f7` |
| Stock Arrow `ThirdpartyToolchain.cmake` | 225977 | `49ea79bd3961191bbbf5100d9b61d39aee3247f6d746dc195d65f4f5efceea18` | `63bdd4ab76ee80ee16bbd98637993c76201cd363` |
| Arrow Boost forward | 1011 | `75926dfa7462ead841a63fd5b20026079e6e69e3243084b89664f8c4421cb099` | `9f77d4b5bb2c25cc830b2642952097c6467e3f25` |
| Arrow Boost inverse | 1011 | `71355c40f290865b8f58591640c8a7a42553f1bc0ce5c9856a5a99773a5eac04` | `ec3f215d87c35aec3e8db489c8b9479bafdb7340` |

The selected Arrow Boost hunk adds 636 bytes, 11 lines and removes no lines. On the authenticated exact full stock file its expected new length is 226,613 bytes. The full new SHA-256 and Git blob are not yet established; verify the complete original body and unique context, derive the candidate, and require exact full reverse reconstruction before any actual source use. Do not substitute a mock full new digest.

## 1. Genuine zlib static target, explicit default-off WASIp1 option

In the preceding real stock build, all 15 static zlib native member roles completed. The outer stock build nevertheless failed on the example links attempting to consume the stock shared target. No repaired `libz.a` install or completed outer provider stage follows from that partial result.

The original stock CMake file unconditionally declares `zlib` as SHARED and `zlibstatic` as STATIC; generic `BUILD_SHARED_LIBS=OFF` alone does not delete an explicit SHARED target. Stock examples default ON and link the shared target. The three-hunk patch adds exactly 21 lines and removes none. Default `ZLIB_LX_WASI_STATIC_ONLY=OFF` preserves the original behavior. The explicit selected mode requires real `WASI`, processor `wasm32`, C compiler target `wasm32-wasip1`, four-byte pointers, `BUILD_SHARED_LIBS=OFF`, and `ZLIB_BUILD_EXAMPLES=OFF`; it fails on mismatch. The selected branch excludes the shared target and its properties, leaves all 15 actual stock C sources and the genuine static target/includes unchanged, sets the real static target's `OUTPUT_NAME` to `z`, and selects its actual archive install. It preserves the genuine stock public header, pkg-config and manual install paths. Do not relabel an old archive by hand, fake an installed archive or stamp, drop a compression capability, or spoof Unix/target variables.

Authenticate the original source bodies and exact stock generated configuration first. In a fresh owned source derivative, use `patch -p1 --dry-run --forward`, then the exact forward patch with unique context, verify the full new source pin, and independently reverse to the exact original. Preserve original source and prior native outputs. The following is a general parameterized stock recipe, not an exact historical command or execution instruction:

```sh
"$CMAKE" -S "$ZLIB_SOURCE" -B "$ZLIB_BUILD" -G "Unix Makefiles" \
  -DCMAKE_TOOLCHAIN_FILE="$WASI_TOOLCHAIN_FILE" \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$ZLIB_INSTALL" \
  -DBUILD_SHARED_LIBS=OFF -DBUILD_STATIC_LIBS=ON -DBUILD_TESTING=OFF \
  -DZLIB_BUILD_EXAMPLES=OFF -DZLIB_LX_WASI_STATIC_ONLY=ON
```

Retain the actual other authenticated existing compiler/options/include/order and generated dependency context. If using previous real native members, require unchanged actual compile inputs/flags, generated `zconf.h`, stock header and full member identities before reuse. Verify the real generated target and the actual archive/install plan before one real archive operation. The selected static target must build and install an actual `libz.a` with all 15 genuine members, actual correct headers and package metadata. No claim that this selected derivative or repaired installation has been executed. The outer stock provider completion must be proven from its real remaining build/install/done behavior, not fabricated completion stamps.

## 2. Pair canonical whole Boost 1.81.0 with its own official checksum

The Arrow stock default uses its trimmed Boost 1.81.0 archive, whose checksum is `9e0ffae35528c35f90468997bc8d99500bf179cbae355415a89a600c38e13574`. Its stock trimming script explicitly derives a reduced subset from whole Boost; same version is not archive byte equality. The stock source lock is loaded from `cpp/thirdparty/versions.txt` (public 15,119 bytes, SHA-256 `737647335af8b502d4aa12e51cbb479fa7d7652b25910097e0fb85d6ee70a15a`, Git blob `9af3a05e60bb70bd20a0b612bc431e6dd77465a2`) and used with the pre-existing `ARROW_BOOST_URL` environment selector. An archive selected by a different URL must not be accepted under the trimmed hash or via a fake hash override.

The genuine distinct official full release [`boost_1_81_0.tar.gz`](https://archives.boost.io/release/1.81.0/source/boost_1_81_0.tar.gz) is 140,221,178 bytes, exact SHA-256 `205666dea9f6a7cfed87c7a6dfbeb52a2c1b9de55712c9c1a87735d7181452b6`, from the official [release checksum metadata](https://archives.boost.io/release/1.81.0/source/boost_1_81_0.tar.gz.json), release commit `da041154c6bac1a4aa98254a7d6819059e8ac0b0`. The canonical whole archive has not yet been acquired or physically admitted at the source-candidate boundary; the distinct prior trimmed mirror was not admitted. No alias/equivalence, archive expansion fit, source header completeness or compilation is claimed.

The single hunk adds 11 lines in the existing environment selector: only an exact literal canonical official URL selects the exact canonical checksum; the parsed stock version and original trimmed checksum are checked first with a fatal mismatch. No unset/default/other URL behavior is changed. No arbitrary checksum parameter, stock version file change, hidden fetch or automatic fallback. The selected scope is Arrow's actual stock header-only Boost target; no compiled Boost library or arbitrary whole release provider is substituted.

Verify exact stock source/hash and the unique reversible patch before selecting the canonical URL in the existing stock CMake configuration:

```sh
export ARROW_BOOST_URL='https://archives.boost.io/release/1.81.0/source/boost_1_81_0.tar.gz'
```

This is the source selector only; it is not permission to download or execute. Obtain and admit only the exact public archive under approved bounded conditions, require the exact full size/SHA and safe extraction before actual use, and inspect the generated real stock URL/checksum/dependency metadata. An actual archive-generation or provider run must reuse only authenticated material, without hidden acquisition or a substituted archive, and must stop if the canonical full body, expected stock guard, generated dependency target, real headers or resource fit are missing. Verify actual post-configuration compile/dependency equivalence for any earlier native roles before reuse; do not blindly rebuild or treat changed source/build paths as evidence of equivalent native inputs.

## Actual evidence boundary

The independently checked prior stock zlib static archive contains 15 genuine native member roles, but that stock partial build did not establish the required real installation. Separately, the existing reported real stock Snappy 1.2.2 configure/build/install completed an installed static archive of four genuine members and four headers, from the exact admitted public [stock versioned source archive](https://github.com/google/snappy/archive/1.2.2.tar.gz), 1,108,618 bytes, SHA-256 `90f74bc1fbf78a6c56b3c4a082a05103b3a56bb17bca1a27e052ea11723292dc` (genuine source-body pin, not a built digest). This distinct provider milestone does not establish the zlib or Boost source candidates as executed. No Snappy source body is redistributed; retain its original stock license and attribution. No binary, built hash, private receipt or generated artifact is distributed here.

Genuine remaining dependencies, the selected source derivatives, actual generated graph/reuse checks, complete provider archives, final same-guest CPython native strict link, original scientific and regression workload, runtime compatibility, retrieval, and module/aggregate fit are separate required stages. This source candidate does not establish a formal or runtime capability gain.

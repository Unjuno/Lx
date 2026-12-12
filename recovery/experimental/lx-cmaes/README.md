# cmaes 0.13.1: optional source ZIP for L1

This is a reproducible ZIP of the [official source revision](https://github.com/CyberAgentAILab/cmaes/tree/d4d96d98d6ab23e2ee86b6922b19eae5b4cb8f6e), not the published PyPI wheel. The packer verifies the pinned Git blobs and includes the unchanged MIT license. It performs no runtime pip installation or SciPy import masking.

Use the [license-fixed recipe](L1-LICENSE-FIX.md) and the content ID listed in the [fleet guide](../../../dispatch/FLEET.md#verified-opt-in-profiles-on-l1-v68). The old 50,209-byte ZIP is historical and cannot pass L1's filename rules; do not register it for reuse. The corrected 50,217-byte ZIP was loaded by zipimport on L1 and completed a two-dimensional 128-evaluation fixture. [Exact code and receipt](../../../docs/evidence/l1-cmaes-0131-license-fixed-canary.json). This is opt-in, not a change to the default runtime or a claim about the entire API.

# cmaes optional L1 candidate

This is a reproducible ZIP of the [official source revision](https://github.com/CyberAgentAILab/cmaes/tree/d4d96d98d6ab23e2ee86b6922b19eae5b4cb8f6e), not the published PyPI wheel. All runtime source modules remain unchanged; the packer verifies the pinned Git blobs and includes the original MIT license. No runtime pip installation or SciPy import masking.

```
python build_cmaes.py PINNED_SOURCE cmaes.zip
PYTHONPATH="$PWD/cmaes.zip" python smoke_cmaes.py
```

Two local ZIP builds were byte-identical: `50209 8036137850368fe6f6e6363d2b70b45ec6fcd05fe9342e296460fcdfc5955aea` (size in bytes then SHA-256). The local stock `cmaes.CMA` returned best `0.0000276364564592599` from `128` objective evaluations from initial objective 13.8125. The local SciPy environment and L1 differ, so this test does not establish L1 startup, fuel or numerical behavior. Existing Site is unchanged.

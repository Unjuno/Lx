# Offline matrix backward and nonlinear Hessian–vector product

The [legacy PyTorch CPU fixture](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L18)
uses a 2×2 tensor `[[1,2],[3,4]]`, sums the squares and checks that
backward agrees with `2*x`. This candidate actually differentiates
the same loss with archived **Autograd 1.9.1**. Its explicit float32
matrix has loss **30**, shape **2×2** and gradient **[[2,4],[6,8]]**.
The old fixture computes its expectation, not a saved stdout digest;
this matches that arithmetic result, not a new PyTorch binary run.

The distinct second-order case uses a shared nonlinear intermediate:
`f(X)=det(X)^2+sum(X^2)`. For the same matrix and the direction
`V=[[1,-2],[0.5,3]]`, float64 Autograd produces **34** for the loss,
**[[-14,16],[14,4]]** for the gradient, **−27** for its contraction with
V, and **[[86,−74],[−55,26]]** for the Hessian–vector product.
Independently, for (J=∇det(X)) the gradient is (2det(X)J+2X)
and the directional derivative of that gradient is
(2(J:V)J+2det(X)D_VJ+2V). A second, unequal test direction is
checked against a centered difference of this closed-form gradient.

To run the exact archived test locally:

```sh
node replay_autograd_matrix_archived.mjs /path/to/existing/archive \
  wasi_autograd_matrix_backward.py
```

The existing older local runner verifies eight shim files and both
archives before executing the unchanged source. Inside WASI, the
fixture checks version and the exact bundled import path. Output is
294 bytes, SHA-256
`5beb280dedae7c46a312e2a7128dfcde8556fa2889fc09e7d9c538d135d56e2c`;
exit 0, empty stderr, **198,092,636** of 350,000,000 fuel.
A host check of the same 40 Autograd files extracted from that archive
and host NumPy passed all five tests. It used the archived package,
not a newly obtained wheel. The extracted host-only ZIP need not be
published.

Both operations accept only finite, bounded 2×2 floating matrices with
the stated dtype. The second-order case is a separate numerical
check, not an assertion about legacy PyTorch behavior. This is actual
Autograd support in the exact archived runtime only, not PyTorch,
CUDA, JIT, generic tensor autodiff, or a new hosted result. No Sites
operation was performed.

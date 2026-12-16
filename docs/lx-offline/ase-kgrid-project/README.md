# Original ASE shifted reciprocal grid for a coupled slab

ASE 3.25.0 public Monkhorst–Pack generation, offset recovery and
reciprocal coordinate conversion verified in the ordinary local
offline WASI project route. Official ASE wheel and existing runtime only.
This prepares k-points but **does not run DFT, predict a band structure,
or validate a real material**. No Sites or binary changes.

A skew in-plane slab uses a 4×6×1 grid, shifted by (1/8, 1/24, 0).
All 24 full reduced and Cartesian rows are independently checked:
the oracle enumerates the grid in integer indices and solves the
triangular reciprocal relation A·k = 2πs directly. Maximum deviation
is 5.552e-17 in scaled values and 3.331e-16 Å⁻¹ in Cartesian values.
Going back to scaled coordinates leaves residual 2.221e-16;
centering gives inversion pairs.

For a toy Fourier band cos(x) + cos(y)/2 + cos(x+y)/4, finite
roots-of-unity sums give exactly zero mean and second moment 21/32,
including under the chosen offset. The guest gave mean 3.701e-17
and second moment 0.65625 exactly. This checks grid quadrature,
not an electronic calculation.

One single assigned guest claim, stop observed, successful exit,
and two equal read-only result recoveries. 446,705,276 of 650M fuel,
unchanged 96 MiB cap, 3.412 s. The pinned input is reconstructed
with `python pack.py >kgrid.json`; the recorded output can be
checked without launching a guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
node oracle.mjs recovered.json
```

Project: `8b25cb45a2a6a3fa1d8b1c967f256250e3b0e22abe72d001a7487e0fde768701`.
START: `6598308ec5bae4bea1288d59a383dff7e91656db4385224885bb3f97a3851aff`.
Terminal: `71c83166d850d7483ebc79c57f85d53fa99673f8cb5ca1b83c5bd2141b12220d`.
Stdout: `cba96ccdd55f66c40ad1d0b042bb5f3c40dcfeb36761bfeb620ab0fbaf1550b9`.

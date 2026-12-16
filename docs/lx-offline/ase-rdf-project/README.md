# ASE periodic mixed-species radial distributions

Verified the original ASE 3.25.0 `ase.geometry.rdf.get_rdf` on five
Si/O sites in an 8 Å fully periodic box, not an empirical structure
or hosted release. Seven half-Å bins span radii through 3.5 Å.
Independent integer minimum images enumerate 7 in-cutoff unique pairs,
3 out-of-cutoff pairs, 3 wrapped pairs and 2 exact bin boundaries.
Using exact spherical shell volumes, all pair counts are independently
recovered from the RDF.

| Channel | Directed pair counts in the seven shells | Coordination at cutoff |
| --- | --- | ---: |
| All | 2, 0, 0, 4, 4, 2, 2 | 2.8 |
| Si → O | 1, 0, 0, 1, 1, 1, 0 | 4/3 |
| O → Si | 1, 0, 0, 1, 1, 1, 0 | 2 |
| Si → Si | 0, 0, 0, 2, 2, 0, 2 | 2 |
| O → O | 0, 0, 0, 0, 0, 0, 0 | 0 |

ASE 3.25 partial RDF divides directed counts by the selected central
species count times **total** number density times shell volume. It
does not use the target species' number density for this
normalization. Coordination integrates against total density, so
Si→O and O→Si differ with their unequal central counts. Bin centers
matched exactly; maximum RDF error 1.137e-13, coordination error
4.441e-16, recovered count error 4.441e-15.

Ordinary local runner: one claim, exit 0/stop observed, two equal
read-only result recoveries, 148,932,067 of 650M fuel, 96 MiB cap,
1.663 s. `python pack.py >rdf.json` reconstructs the input.
The exact archived output can be checked without running another guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"], end="")' > recovered.json
node oracle.mjs recovered.json
```

Project: `2f5ef5c3b13723729dd10ada4fda80d567675894d31bf6147688cabe4c3ef2cb`.
START: `fd6eccd1a2aca82c527ab0e62d416f7271e9eca4b875b5993327d3c9697f9ac4`.
Terminal: `b2ec71403b7cf29912f933c8af98552d287f25df4f6fee8212340f7bf6963ec8`.
Stdout: `54d40640c3b7bf7c1fb4d81da1e182a55fd882bdd60b3baa49d475887be73925`.
No binaries, runtime or Sites changes.

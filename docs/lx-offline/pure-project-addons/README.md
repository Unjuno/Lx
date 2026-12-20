# Optional pure-Python Project profiles (offline)

These add-ons are not baked into LX's default runtime. Each profile packs
the unmodified, individually locked upstream source and licenses from the
listed wheels and mounts them using the existing read-only Project size
limit. No third-party installer runs. The base is the exact public v43
ODE WASM/Python pair reconstructed from checked-in v38 parts.

A compatible script imports the selected package from the Project ZIP:
```python
import sys
sys.path.insert(0, '/work/project.zip')
```

`pack_public.py OUTPUT --wheels ALREADY_AVAILABLE_WHEEL_DIRECTORY` builds
the declared profiles without a network. The single batch workflow retrieves
only the declared official-wheel files once; it checks the original wheel
sizes and SHA-256, WHEEL platform, selected members against RECORD and
a separate source lock, licenses, and Project size before running any guest.

The check performs one genuine WASI execution per fixed synthetic workload,
then two independent subprocess reads of the same saved local result and a
standard-library numerical or semantic check. This is an offline/local disk
check, not an R2 or production run and not an additional legacy Linux case.
No CI artifacts or internal evidence are published by this batch.

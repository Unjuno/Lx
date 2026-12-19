import hashlib, json, os, sys
if sys.platform == 'wasi':
    os.environ['HOME'] = '/work'
    no_config = '/work/.lx-ase-no-config.ini'
    assert not os.path.exists(no_config)
    os.environ['ASE_CONFIG_PATH'] = no_config
import ase
assert ase.__version__ == '3.25.0'
if sys.platform == 'wasi':
    assert ase.__file__ == '/lx-deps/ase/__init__.py'
    with open(ase.__file__, 'rb') as init_file:
        assert hashlib.sha256(init_file.read(401)).hexdigest() == 'a6ff46b42d9e5820ea90a521f3fbfb103b6dea89233d70592ab6bf3a02da4f11'
import numpy as np
from ase.build import bulk
from ase.calculators.emt import EMT
assert os.path.isdir('/work')
a=bulk('Cu','fcc',a=3.6,cubic=True);a.calc=EMT(directory='/work');e=a.get_potential_energy();f=a.get_forces();assert len(a)==4 and np.isfinite(e) and f.shape==(4,3) and np.max(np.abs(f))<1e-6
assert abs(float(e) - (-0.0267550747432)) < 1e-10
assert np.all(a.get_pbc())
d=a.get_all_distances(mic=True)[np.triu_indices(len(a),1)]
assert np.all(np.abs(d - 3.6/np.sqrt(2.0)) < 1e-12)
assert abs(a.get_volume() - 46.656) < 1e-10
out={'atoms':len(a),'energy_ev':round(float(e),8),'max_force_ev_a':round(float(np.max(np.abs(f))),8),'mic_a':round(float(d[0]),8),'pbc':a.get_pbc().tolist(),'volume_a3':round(float(a.get_volume()),8)}
sys.stdout.write(json.dumps(out,sort_keys=True,separators=(',',':')))

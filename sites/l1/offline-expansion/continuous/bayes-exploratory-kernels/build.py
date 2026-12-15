"""Repackage reviewed source closures; never fetch, compile, or run upstream code."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent


def source_files(root):
    pins = json.loads((HERE / 'sources.json').read_bytes())
    sources = {}
    for key, meta in pins.items():
        for path, ids in meta['files'].items():
            raw = (root / key / path).read_bytes()
            git = hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()
            if (hashlib.sha256(raw).hexdigest(), git) != (ids['sha256'], ids['git_blob']):
                raise ValueError('source mismatch: ' + key + '/' + path)
            sources[key + '/' + path] = raw.decode('utf-8')
    return sources


def select(src, *names):
    # Start at the def/class, not a JIT decorator. Preserve the actual body.
    defs = {node.name: node for node in ast.parse(src).body
            if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    return '\n\n'.join(ast.get_source_segment(src, defs[n]) for n in names) + '\n'


def modules(src):
    header = '# Modified in LX: operation-only source closure. See NOTICES/ in this archive.\n'
    np = 'import numpy as np\n'
    array = src['pymc/pymc/step_methods/arraystep.py']
    met = src['pymc/pymc/step_methods/metropolis.py']
    pymc = (array[:array.index('from abc')] + header + np + 'import numpy.random as nr\n' +
            select(met, 'Proposal', 'NormalProposal') + select(array, 'metrop_select'))
    diag = src['numpyro/numpyro/diagnostics.py']
    numpyro = (diag[:diag.index('"""')] + header + np + 'from numpy.typing import NDArray\n' +
               select(diag, '_compute_chain_variance_stats', 'gelman_rubin',
                      'split_gelman_rubin', 'hpdi'))

    um = src['umap/umap/umap_.py']
    constants = um[um.index('SMOOTH_K_TOLERANCE ='):um.index('DISCONNECTION_DISTANCES =')]
    graph = select(um, 'fuzzy_simplicial_set')
    # Only accept caller-supplied neighbours. Never substitute a neighbour search.
    lo = graph.index('        knn_indices, knn_dists, _ = nearest_neighbors(')
    hi = graph.index('    knn_dists = knn_dists.astype', lo)
    graph = (graph[:lo] + '        raise NotImplementedError("supply precomputed kNN")\n'
             + graph[hi:])
    umap = (um[:um.index('from __future__')] + header +
            '# Numba decorators omitted; neighbour search excluded.\n' +
            np + 'import scipy.sparse\n' + constants +
            select(um, 'smooth_knn_dist', 'compute_membership_strengths') + graph)

    valid = src['hdbscan/hdbscan/validity.py']
    link = src['hdbscan/hdbscan/_hdbscan_linkage.pyx']
    if 'from numpy import isclose' not in src['hdbscan/hdbscan/hdbscan_.py']:
        raise ValueError('isclose source changed')
    # The complete dense linkage loop is already NumPy. Remove C declarations
    # and rely on the float64 result array to cast both vertex indices.
    lo = link.index('    result = np.zeros((distance_matrix.shape[0] - 1, 3))')
    hi = link.index('    return result', lo) + len('    return result')
    loop = link[lo:hi]
    if loop.count('<double> ') != 2:
        raise ValueError('linkage source changed')
    mst = 'def mst_linkage_core(distance_matrix):\n' + loop.replace('<double> ', '') + '\n'
    hdb = select(valid, 'all_points_core_distance', 'max_ratio', 'distances_between_points',
                 'internal_minimum_spanning_tree', 'density_separation', 'validity_index')
    # Remove only the two non-precomputed branches, including optional imports.
    for start, end in (('        subset_X = ', '    if no_coredist:'),
                       ('        cluster1 = ', '    if no_coredist:')):
        lo = hdb.index(start)
        hi = hdb.index(end, lo)
        hdb = (hdb[:lo] + '        raise NotImplementedError("use metric=precomputed")\n'
               + hdb[hi:])
    hdbscan = (link[link.index('# Minimum'):link.index('import numpy')] + header +
               '# Precomputed only; dense Cython loop ported as described in build.py.\n' +
               np + 'from numpy import isclose\n' + mst + hdb)
    return {'pymc': pymc, 'numpyro': numpyro, 'umap': umap, 'hdbscan': hdbscan}


def build(root, output):
    src = source_files(root)
    files = {'lx_kernels/__init__.py': '"""Scoped LX operations; not upstream packages."""\n'}
    for key, source in modules(src).items():
        ast.parse(source)
        files['lx_kernels/' + key + '.py'] = source
    for path, source in src.items():
        if '/LICENSE' in path:
            files['NOTICES/' + path] = source
    files['NOTICES/sources.json'] = (HERE / 'sources.json').read_text()
    with ZipFile(output, 'x') as z:
        for path, body in sorted(files.items()):
            info = ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, body.encode('utf-8'))
    print(hashlib.sha256(output.read_bytes()).hexdigest(), output.name, output.stat().st_size)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    a = parser.parse_args()
    build(a.input, a.output)

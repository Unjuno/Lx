"""Unit-square Dirichlet Poisson, P1 triangles, implemented with SciPy CSR."""
import json
import sys
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import spsolve

# Degree-five quadrature on a triangle; normalized weights sum to one.
BARY = np.array([
    [1/3, 1/3, 1/3],
    [.059715871789770, .470142064105115, .470142064105115],
    [.470142064105115, .059715871789770, .470142064105115],
    [.470142064105115, .470142064105115, .059715871789770],
    [.797426985353087, .101286507323456, .101286507323456],
    [.101286507323456, .797426985353087, .101286507323456],
    [.101286507323456, .101286507323456, .797426985353087],
])
WEIGHT = np.array([.225] + [.132394152788506]*3 + [.125939180544827]*3)


def solve_square(n=16):
    """-Laplacian u = 2*pi^2*sin(pi*x)*sin(pi*y), u=0 on the boundary."""
    if type(n) is not int or not 2 <= n <= 32:
        raise ValueError("mesh size must be an integer from 2 through 32")
    side = n + 1
    lattice = np.arange(side)
    ix, iy = np.meshgrid(lattice, lattice, indexing="ij")
    nodes = np.column_stack((ix.ravel(), iy.ravel())) / n
    ll = (ix[:-1, :-1] * side + iy[:-1, :-1]).ravel()
    # Counterclockwise triangles, split across the upper-left/lower-right edge.
    triangles = np.concatenate((
        np.column_stack((ll, ll + side, ll + 1)),
        np.column_stack((ll + side + 1, ll + 1, ll + side)),
    ))
    v = nodes[triangles]
    e1, e2 = v[:,1] - v[:,0], v[:,2] - v[:,0]
    jac = e1[:,0]*e2[:,1] - e1[:,1]*e2[:,0]
    if np.any(jac <= 0):
        raise ArithmeticError("invalid triangle orientation")
    area = jac / 2

    # The gradients of the three barycentric P1 functions are constant.
    edges = np.roll(v, -1, axis=1) - np.roll(v, -2, axis=1)
    grad = np.stack((edges[:,:,1], -edges[:,:,0]), axis=-1) / jac[:,None,None]
    elem = area[:,None,None] * (grad @ np.swapaxes(grad, 1, 2))
    points = BARY @ v
    truth = np.sin(np.pi*points[:,:,0])*np.sin(np.pi*points[:,:,1])
    local_rhs = ((2*np.pi**2*truth * WEIGHT) @ BARY) * area[:,None]

    # Assemble only unconstrained degrees of freedom (zero known boundary).
    interior = ((ix > 0) & (ix < n) & (iy > 0) & (iy < n)).ravel()
    ndof = (n-1)**2
    ids = np.full(nodes.shape[0], -1, dtype=np.int64)
    ids[interior] = np.arange(ndof)
    local_ids = ids[triangles]
    r = np.repeat(local_ids, 3, axis=1).ravel()
    c = np.tile(local_ids, (1,3)).ravel()
    keep = (r >= 0) & (c >= 0)
    A = csr_matrix((elem.reshape(-1)[keep], (r[keep], c[keep])), shape=(ndof,ndof))
    A.eliminate_zeros()
    rhs = np.zeros(ndof)
    inside = local_ids >= 0
    np.add.at(rhs,local_ids[inside],local_rhs[inside])
    u = np.zeros(nodes.shape[0])
    u[interior] = spsolve(A, rhs)

    rel_residual = float(np.max(np.abs(A @ u[interior] - rhs)) / np.max(np.abs(rhs)))
    boundary_max = float(np.max(np.abs(u[~interior])))
    error = u[triangles] @ BARY.T - truth
    l2_error = float(np.sqrt(area @ ((error*error) @ WEIGHT)))
    if (not np.isfinite(u).all() or not np.isfinite(l2_error)
            or not rel_residual <= 1e-10 or boundary_max != 0):
        raise ArithmeticError("Poisson solve did not satisfy residual and boundary checks")
    return dict(dofs=int(nodes.shape[0]), interior=ndof, triangles=int(len(triangles)),
                nnz=int(A.nnz), l2_error=l2_error, residual=rel_residual,
                boundary_max=boundary_max)


def main():
    r = solve_square()
    if (r["dofs"] != 289 or r["interior"] != 225 or r["triangles"] != 512
            or abs(r["l2_error"]-0.005377490066390415)>5e-13):
        raise ArithmeticError("Poisson fixture does not match the independent reference")
    # The old named answer was compact JSON without a trailing newline.
    sys.stdout.write(json.dumps({"dofs":r["dofs"],"l2_error":round(r["l2_error"],8)},
                                separators=(",",":")))


if __name__ == "__main__":
    main()

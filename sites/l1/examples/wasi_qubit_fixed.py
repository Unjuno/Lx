"""Exact original LX isolated qubit: H=σx/2, |0>, observe σz."""
import json
import math

H=((0.,.5),(.5,0.))
Z=((1.,0.),(0.,-1.))
INITIAL=(1.+0j,0.+0j)
TWO=range(2)

def matvec(A,v):
    return tuple(sum(A[i][j]*v[j] for j in TWO) for i in TWO)

def state(t):
    """The old constant Hamiltonian and interval, in hbar=1 units."""
    if type(t) not in (int,float) or not 0<=t<=math.pi:
        raise ValueError('expected t in the original [0,pi] evolution interval')
    # H**2 = I/4; exponentiating its actual matrix gives U(t).
    s=-2j*math.sin(t*.5)
    c=math.cos(t*.5)
    return tuple(c*x+s*y for x,y in zip(INITIAL,matvec(H,INITIAL)))

def z_expectation(psi):
    return sum(a.conjugate()*b for a,b in zip(psi,matvec(Z,psi))).real

def rounded(x):
    return round(x,14)+0.0

if __name__=='__main__':
    times=(0.,math.pi)
    states=[state(t) for t in times]
    norm=[sum(abs(a)**2 for a in v) for v in states]
    midpoint=state(math.pi*.5)
    print(json.dumps({
       'scope':'original_constant_hamiltonian_closed_two_level_case',
       'hbar':1,'h_matrix':H,'observable_z_matrix':Z,
       'times':times,'z_expect':[rounded(z_expectation(v)) for v in states],
       'state_norm_squared':[rounded(v) for v in norm],
       'state_at_pi_re_im':[[rounded(a.real),rounded(a.imag)] for a in states[-1]],
       'midpoint_re_im':[[rounded(a.real),rounded(a.imag)] for a in midpoint]
    },sort_keys=True,separators=(',',':'),allow_nan=False))

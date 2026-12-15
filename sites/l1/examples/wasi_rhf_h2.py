"""Neutral H2, restricted Hartree–Fock, two contracted STO-3G 1s orbitals.
Closed-form Gaussian AO integrals and iterative Roothaan updates, stdlib only.
"""
import itertools
import json
import math

# PySCF v2.8.0 STO-3G hydrogen and Angstrom/bohr conversion.
BOHR=.52917721092
ALPHA=(3.42525091,.62391373,.16885540)
C=(.15432897,.53532814,.44463454)
PI=math.pi
TWO=range(2)
PRIM=list(itertools.product(range(3),repeat=2))

def _boys0(t):
    if t==0.:
        return 1.
    root=math.sqrt(t)
    return .5*math.sqrt(PI)*math.erf(root)/root

def _valid_dist(R):
    if type(R) not in (int,float) or not .35/BOHR<=R<=1.4/BOHR:
        raise ValueError('neutral H2 bond must be 0.35..1.40 Angstrom')

def AO_integrals(R):
    _valid_dist(R)
    centers=(0.,R)
    norm_primitive=[c*(2*a/PI)**.75 for a,c in zip(ALPHA,C)]
    scale=math.fsum(
        norm_primitive[i]*norm_primitive[j]*(PI/(ALPHA[i]+ALPHA[j]))**1.5
        for i,j in PRIM
    )**-.5
    coeff=[c*scale for c in norm_primitive]
    products={}
    for i,j in itertools.product(TWO,repeat=2):
        X,Y=centers[i],centers[j]
        Q=[]
        for k,l in PRIM:
            a,b=ALPHA[k],ALPHA[l]
            p=a+b; mu=a*b/p
            sep=mu*(X-Y)**2
            P=(a*X+b*Y)/p
            K=coeff[k]*coeff[l]*math.exp(-sep)
            Q.append((p,P,K,mu,sep))
        products[i,j]=Q
    def overlap(q):
        return math.fsum(K*(PI/p)**1.5 for p,P,K,mu,sep in q)
    def kinetic(q):
        return math.fsum(K*(PI/p)**1.5*mu*(3.-2*sep) for p,P,K,mu,sep in q)
    def nuclear(q):
        return math.fsum(-K*2*PI/p*_boys0(p*(P-X)**2) for p,P,K,mu,sep in q for X in centers)
    S,T,V=([[f(products[i,j]) for j in TWO] for i in TWO] for f in (overlap,kinetic,nuclear))
    ERI={}
    for i,j,k,l in itertools.product(TWO,repeat=4):
        ERI[i,j,k,l]=math.fsum(
         2*PI**2.5*K*L/(p*q*math.sqrt(p+q))*_boys0(p*q/(p+q)*(P-Q)**2)
         for p,P,K,_,_ in products[i,j] for q,Q,L,_,_ in products[k,l]
        )
    return S,T,V,ERI

def _mm(a,b):
    return [[math.fsum(a[i][k]*b[k][j] for k in TWO) for j in TWO] for i in TWO]

def _dot(a,b):
    return math.fsum(a[i][j]*b[i][j] for i,j in itertools.product(TWO,repeat=2))

def _delta(a,b):
    return max(abs(a[i][j]-b[i][j]) for i,j in itertools.product(TWO,repeat=2))

def _scf(R,max_cycles):
    S,T,V,G=AO_integrals(R)
    H=[[T[i][j]+V[i][j] for j in TWO] for i in TWO]
    invp=1/math.sqrt(S[0][0]+S[0][1])
    invm=1/math.sqrt(S[0][0]-S[0][1])
    W=[[(invp+invm)*.5,(invp-invm)*.5],[(invp-invm)*.5,(invp+invm)*.5]]
    def fock(P):
        return [[H[i][j]+math.fsum(P[k][l]*(G[i,j,k,l]-.5*G[i,k,j,l])
                 for k,l in itertools.product(TWO,repeat=2)) for j in TWO] for i in TWO]
    def build(F):
        Rf=_mm(W,_mm(F,W)); a,b,d=Rf[0][0],(.5*(Rf[0][1]+Rf[1][0])),Rf[1][1]
        gap=math.hypot(a-d,2*b)
        theta=.5*math.atan2(2*b,a-d)
        lo=(-math.sin(theta),math.cos(theta))
        c=[math.fsum(W[i][j]*lo[j] for j in TWO) for i in TWO]
        return [[2*c[i]*c[j] for j in TWO] for i in TWO],[(a+d-gap)*.5,(a+d+gap)*.5]
    # Deliberately broken left/right density to make the recurrence observable.
    P=[[2./S[0][0],0.],[0.,0.]]
    energy_before=math.inf
    for cycle in range(1,max_cycles+1):
        Q,_=build(fock(P))
        Fq=fock(Q)
        _,eps=build(Fq)
        energy=.5*(_dot(Q,H)+_dot(Q,Fq))+1./R
        density_residual=_delta(Q,P)
        if density_residual<1e-12 and abs(energy-energy_before)<1e-13:
            residual=_delta(_mm(Fq,_mm(Q,S)),_mm(S,_mm(Q,Fq)))
            identity=_delta(_mm(Q,_mm(S,Q)),[[2*Q[i][j] for j in TWO] for i in TWO])
            return dict(distance_bohr=R,basis='STO-3G',molecule='H2',method='RHF',charge=0,spin=0,
              basis_functions=2,converged=True,cycles=cycle,energy_hartree=energy,
              electronic_hartree=energy-1./R,nuclear_hartree=1./R,mo_energy=eps,
              overlap_01=S[0][1],electrons=_dot(Q,S),density_residual=density_residual,
              residual_fps_spf=residual,idempotency_2P=identity,core_00=H[0][0],
              eri_independent=[G[0,0,0,0],G[0,0,1,1],G[0,0,0,1],G[0,1,0,1]])
        # A fixed damping stabilizes this particular bounded RHF problem.
        P=[[(P[i][j]+Q[i][j])*.5 for j in TWO] for i in TWO]
        energy_before=energy
    raise ValueError('H2 RHF did not converge within bound')

def solve(angstrom=.74,*,max_cycles=96):
    if type(angstrom) not in (int,float) or not .35<=angstrom<=1.4:
        raise ValueError('neutral H2 bond must be 0.35..1.40 Angstrom')
    if type(max_cycles) is not int or not 1<=max_cycles<=96:
        raise ValueError('max_cycles outside bounds')
    return _scf(angstrom/BOHR,max_cycles)

if __name__=='__main__':
    metrics=solve(.74)
    # Float libm outputs may otherwise vary in their least significant bit.
    for k,v in metrics.items():
        if type(v) is float: metrics[k]=round(v,13)
        if isinstance(v,list): metrics[k]=[round(e,13) for e in v]
    metrics['angstrom']=.74
    print(json.dumps(metrics,sort_keys=True,separators=(',',':'),allow_nan=False))

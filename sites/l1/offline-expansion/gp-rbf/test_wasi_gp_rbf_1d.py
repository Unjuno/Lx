"""Tests against an independent analytic two-training-point GP oracle."""
import math
import unittest
import numpy as np
from wasi_gp_rbf_1d import gp_rbf_1d


class GaussianProcessTests(unittest.TestCase):
    def test_two_by_two_closed_form(self):
        points=(-1.0,1.0)
        targets=(0.6,1.4)
        query=(-1.0,0.0,0.5,1.0,3.0)
        ell,signal,noise=0.8,1.7,0.15
        def k(a,b):
            return signal*math.exp(-(a-b)**2/(2*ell**2))
        diag=signal+noise
        off=k(*points)
        det=diag*diag-off*off
        def solve(u,v):
            return ((diag*u-off*v)/det,(diag*v-off*u)/det)
        alpha=solve(*targets)
        means=[]; variances=[]
        for t in query:
            u,v=[k(p,t) for p in points]
            a,b=solve(u,v)
            means.append(u*alpha[0]+v*alpha[1])
            variances.append(signal-u*a-v*b)
        logp=-0.5*(sum(a*b for a,b in zip(alpha,targets))+math.log(det)+2*math.log(2*math.pi))
        m,s,L=gp_rbf_1d(points,targets,query,length_scale=ell,signal_variance=signal,noise_variance=noise)
        np.testing.assert_allclose(m,means,rtol=0.0,atol=2e-14)
        np.testing.assert_allclose(s,variances,rtol=0.0,atol=2e-14)
        self.assertAlmostEqual(L,logp,places=13)
        self.assertLess(s[0],s[1])
        self.assertLess(abs(s[-1]-signal),0.004)

    def test_training_and_query_permutations(self):
        x=[-2.,0.,0.5,1.4]
        y=[0.5,0.1,-0.4,0.2]
        q=[-0.9,0.7,0.0]
        params=dict(length_scale=0.7,signal_variance=0.9,noise_variance=0.13)
        m,s,L=gp_rbf_1d(x,y,q,**params)
        t=[3,0,2,1]
        v,w,M=gp_rbf_1d([x[i] for i in t],[y[i] for i in t],q[::-1],**params)
        np.testing.assert_allclose(v,m[::-1],rtol=0.0,atol=2e-14)
        np.testing.assert_allclose(w,s[::-1],rtol=0.0,atol=2e-14)
        self.assertAlmostEqual(L,M,places=13)

    def test_duplicate_observation_coordinates_with_noise_are_supported(self):
        m,s,L=gp_rbf_1d([0,0],[1,1],[0,5],length_scale=1.0,signal_variance=1.0,noise_variance=0.2)
        self.assertAlmostEqual(m[0],2/2.2,places=13)
        self.assertAlmostEqual(s[0],1-2/2.2,places=13)
        self.assertTrue(math.isfinite(L))

    def test_no_hidden_jitter_or_invalid_input_acceptance(self):
        base=dict(length_scale=1.0,signal_variance=1.0,noise_variance=0.1)
        for x,y,q,over in (
          ([],[],[0.],{}),([0.],[0.,1.],[0.],{}),([[0.]],[1.],[0.],{}),
          ([0.],[float('nan')],[0.],{}),([0.],[0.],[complex(1,0)],{}),
          ([0.],[0.],[0.],{'length_scale':0}),
          ([0.],[0.],[0.],{'signal_variance':float('inf')}),
          ([0.],[0.],[0.],{'noise_variance':-1}),
          ([0.],[0.],[0.],{'noise_variance':True}),
          ([0,0],[1,1],[0.],{'noise_variance':1e-30}),
          ([-1e308,1e308],[1,1],[0.],{}),
          ([0.]*129,[0.]*129,[0.],{}),
          ([0.],[0.],[0.]*257,{}),
        ):
            with self.subTest(x_length=len(x), q_length=len(q), over=over):
                with self.assertRaises(ValueError):
                    gp_rbf_1d(x,y,q,**{**base,**over})


if __name__=='__main__':
    unittest.main()

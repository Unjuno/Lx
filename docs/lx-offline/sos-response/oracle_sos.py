"""Independent 80-digit z-polynomial response and analytic biquad roots."""
import mpmath as mp

def check(sos,freq,fs,observed):
    with mp.workdps(80):
        def exact(x):
            n,d=float(x).as_integer_ratio()
            return mp.mpf(n)/d
        roots=[]
        for _,_,_,a0,a1,a2 in sos:
            a,b,c=map(exact,(a0,a1,a2))
            d=mp.sqrt(b*b-4*a*c)
            roots.extend(((-b+d)/(2*a),(-b-d)/(2*a)))
        radius=max(map(abs,roots))
        if radius>=1:raise ValueError("unstable fixture")
        max_abs=0.;max_rel=0.;max_freq=0.
        for f,x,y in zip(freq,observed[0],observed[1],strict=True):
            z=mp.expj(2*mp.pi*exact(f)/exact(fs))
            h=mp.mpc(1)
            for b0,b1,b2,a0,a1,a2 in sos:
                b0,b1,b2,a0,a1,a2=map(exact,(b0,b1,b2,a0,a1,a2))
                h*=(b0*z*z+b1*z+b2)/(a0*z*z+a1*z+a2)
            err=abs(mp.mpc(exact(y.real),exact(y.imag))-h)
            max_abs=max(max_abs,float(err))
            max_rel=max(max_rel,float(err/max(mp.mpf("1e-12"),abs(h))))
            max_freq=max(max_freq,abs(x-f))
            if err > mp.mpf("2e-11")*max(1,abs(h)) or abs(x-f)>1e-11*max(1,f):
                raise ValueError("frequency/complex response mismatch")
        return dict(max_abs=float(max_abs),max_scaled_error=float(max_rel),max_freq_hz=float(max_freq),
                    pole_radius=mp.nstr(radius,22))

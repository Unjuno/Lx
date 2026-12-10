import mpmath as m
from svgwrite import Drawing
m.mp.dps = 30
# 1-D discrete Poisson toy, fixed boundary. Not a full fluid simulation.
a = m.matrix([[2,-1,0],[-1,2,-1],[0,-1,2]])
u = m.lu_solve(a,m.matrix([1,0,1]))
assert all(abs(z-1)<m.mpf('1e-25') for z in u)
# Equal two-state amplitudes, normalized quantum toy.
p = abs((1/m.sqrt(2))**2)
assert abs(p-m.mpf('0.5'))<m.mpf('1e-25')
d = Drawing(size=(100,40))
d.add(d.polyline(points=[(0,20),(50,20),(100,20)]))
print([int(round(z)) for z in u],m.nstr(p,6),'<svg' in d.tostring())

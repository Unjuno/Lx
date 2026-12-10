import sympy as s
x = s.Symbol('x')
v = s.Matrix([[2,0,-2],[0,2,-1]]).nullspace()[0] * 2
q = s.Matrix([[0,-1],[1,0]]) * s.Matrix([1,0])
psi = s.Matrix([1,1])/s.sqrt(2)
print(s.integrate(x*x,(x,0,1)),list(v),list(q),(psi.T*psi)[0])

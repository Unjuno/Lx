"""Host-only reference tests. The per-coordinate slices are at most quadratic."""
from fractions import Fraction as Q
from random import Random
import unittest
from interaction import derivatives


def reference(a, b, w):
    u, v = map(Q, w)

    def f(i, j):
        x, y = u+i, v+j
        return sum((x*p+y*q-target)**2 for (p,q),target in zip(a,b)) + x*x*y*y

    d0 = (f(1,0) - f(-1,0))/2
    d1 = (f(0,1) - f(0,-1))/2
    d00 = f(1,0) + f(-1,0) - 2*f(0,0)
    d11 = f(0,1) + f(0,-1) - 2*f(0,0)
    d01 = (f(1,1) - f(-1,1) - f(1,-1) + f(-1,-1))/4
    return [f(0,0), [d0,d1], [[d00,d01], [d01,d11]]]


class CrossCheck(unittest.TestCase):
    def test_fixed(self):
        fixture = ([[1,-2],[2,1],[3,0]], [1,0,4], [1.5,-.5])
        expected = [Q(149,16), [Q(67,4), -Q(13,4)],
                    [[Q(57,2), -3], [-3,Q(29,2)]]]
        self.assertEqual(reference(*fixture), expected)
        self.assertEqual(derivatives(*fixture), expected)

    def test_dyadics(self):
        rng = Random(4334)
        for count in (1, 2, 3, 16, 64):
            for _ in range(12):
                a = [[rng.randrange(-8,9), rng.randrange(-8,9)] for _ in range(count)]
                b = [rng.randrange(-16,17) for _ in range(count)]
                w = [rng.randrange(-40,41)/8, rng.randrange(-40,41)/8]
                self.assertEqual(derivatives(a,b,w), reference(a,b,w))

    def test_reject(self):
        a, b, w = [[1,2]], [3], [4,5]
        for invalid in (([],[],w), (a*65,b*65,w), ([[1]],b,w), (a,[],w),
                        (a,b,[4]), (a,[True],w), (a,b,[1,float("nan")]),
                        (a,[float("inf")],w), ([[0,1000001]],b,w), (a,b,"45")):
            with self.assertRaises(ValueError):
                derivatives(*invalid)


if __name__ == "__main__":
    unittest.main()

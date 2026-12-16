# cython: language_level=3
# Serial Euclidean epoch derived from UMAP 0.5.7 (BSD-3-Clause), layouts.py
# and utils.py at 9fc083b71eb9c6879bf36aee9409bfa7d6881fe1.
from libc.math cimport pow
from libc.stdint cimport int32_t, int64_t, uint64_t, uint32_t
cimport cython


cdef inline int64_t step(int64_t state, uint64_t mask, int left, int mix, int right) noexcept:
    cdef uint64_t u = <uint64_t>state
    cdef uint64_t v = (((u << mix) & (<uint64_t>0xffffffff)) ^ u)
    cdef uint64_t shift = v >> right
    if v >> 63:
        shift |= (~<uint64_t>0) << (64 - right)
    return <int64_t>((((u & mask) << left) & (<uint64_t>0xffffffff)) ^ shift)


cdef inline int32_t draw(int64_t[:, ::1] rng, Py_ssize_t j) noexcept:
    rng[j, 0] = step(rng[j, 0], 4294967294, 12, 13, 19)
    rng[j, 1] = step(rng[j, 1], 4294967288, 4, 2, 25)
    rng[j, 2] = step(rng[j, 2], 4294967280, 17, 3, 11)
    return <int32_t><uint32_t>(rng[j, 0] ^ rng[j, 1] ^ rng[j, 2])


def rng_draw(int64_t[:, ::1] states, Py_ssize_t row):
    if states.shape[1] != 3 or row < 0 or row >= states.shape[0]:
        raise ValueError("wrong RNG dimensions or row")
    return draw(states, row)


cdef inline float dist(float[:, ::1] z, Py_ssize_t j, Py_ssize_t k) noexcept:
    cdef float dx = z[j, 0] - z[k, 0]
    cdef float dy = z[j, 1] - z[k, 1]
    cdef float out = dx * dx
    return out + dy * dy


cdef inline double clip(double x) noexcept:
    if x > 4.0:
        return 4.0
    if x < -4.0:
        return -4.0
    return x


def epoch(float[:, ::1] z, const int64_t[::1] head, const int64_t[::1] tail,
          const double[::1] eps, int64_t[:, ::1] rng,
          const double[::1] per_neg, double[::1] next_negative,
          double[::1] next_positive, int n, double a, double b, double alpha):
    cdef Py_ssize_t i, j, k, d, p, samples
    cdef Py_ssize_t count = eps.shape[0], rows = z.shape[0]
    cdef float squared, delta
    cdef double coef, grad
    if (z.shape[1] != 2 or rows < 8 or rows > 128 or rng.shape[0] != rows
            or rng.shape[1] != 3 or head.shape[0] != count or tail.shape[0] != count
            or per_neg.shape[0] != count or next_negative.shape[0] != count
            or next_positive.shape[0] != count or n < 0 or n >= 100
            or count > rows * rows or not (0. < a < 100 and 0. < b < 100 and 0. <= alpha <= 1.)):
        raise ValueError("invalid serial epoch")
    for i in range(count):
        if not (0 <= head[i] < rows and 0 <= tail[i] < rows and
                0.99 <= eps[i] <= 101. and 0.19 <= per_neg[i] <= 21. and
                0. <= next_positive[i] <= 202. and 0. <= next_negative[i] <= 202.):
            raise ValueError("invalid edge or schedule")
        if next_positive[i] > n:
            continue
        j, k = head[i], tail[i]
        squared = dist(z, j, k)
        coef = 0.
        if squared > 0.:
            coef = -2. * a * b * pow(squared, b - 1.) / (a * pow(squared, b) + 1.)
        for d in range(2):
            delta = z[j, d] - z[k, d]
            grad = clip(coef * delta)
            z[j, d] = <float>(z[j, d] + grad * alpha)
            z[k, d] = <float>(z[k, d] - grad * alpha)
        next_positive[i] += eps[i]
        samples = <Py_ssize_t>((n - next_negative[i]) / per_neg[i])
        for p in range(samples):
            k = draw(rng, j) % rows
            squared = dist(z, j, k)
            if squared > 0.:
                coef = 2. * b / ((0.001 + squared) * (a * pow(squared, b) + 1.))
            elif j == k:
                continue
            else:
                coef = 0.
            for d in range(2):
                delta = z[j, d] - z[k, d]
                grad = clip(coef * delta) if coef > 0. else 0.
                z[j, d] = <float>(z[j, d] + grad * alpha)
        next_negative[i] += samples * per_neg[i]

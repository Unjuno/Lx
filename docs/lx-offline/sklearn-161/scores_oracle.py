"""Independent pair-enumeration oracle, no fitted model or third-party dependencies."""
from fractions import Fraction
from itertools import combinations, permutations


def scores(actual, assigned):
    # Use unordered pairs here. scikit-learn's matrix counts both orientations.
    count = [[0, 0], [0, 0]]
    for i, j in combinations(range(len(actual)), 2):
        count[int(actual[i] == actual[j])][int(assigned[i] == assigned[j])] += 1
    (tn, fp), (fn, tp) = count
    n = tp + tn + fp + fn
    rand = Fraction(tn + tp, n)
    expected = Fraction((tp+fn)*(tp+fp) + (tn+fn)*(tn+fp), n*n)
    adjusted = (rand - expected) / (1 - expected)
    fm_squared = Fraction(tp*tp, (tp+fp)*(tp+fn))
    return [[2*tn, 2*fp], [2*fn, 2*tp]], adjusted, rand, fm_squared


if __name__ == "__main__":
    actual = [i // 32 for i in range(96)]
    for mapping in permutations(range(3)):
        predicted = [mapping[j] for j in actual]
        assert scores(actual, predicted)[1:] == (1, 1, 1)
        wrong = predicted.copy()
        for i, group in ((0, 1), (2, 2), (32, 2), (64, 0), (65, 1), (66, 1)):
            wrong[i] = mapping[group]
        observed = scores(actual, wrong)
        assert observed == ([[5776, 368], [362, 2614]], Fraction(155888, 190563),
                             Fraction(839, 912), Fraction(1708249, 2218608))
    print("all 6 label permutations matched:", observed)

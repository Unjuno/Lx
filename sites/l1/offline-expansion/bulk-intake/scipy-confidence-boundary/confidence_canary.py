"""Fixed mean-confidence interval: real SciPy APIs and analytic df=3 oracle."""
import json
import math
import scipy

x = (2,4,5,7)
n = len(x)
mean = sum(x)/n
se = math.sqrt(sum((v-mean)**2 for v in x)/(n*(n-1)))
probability = 0.975
confidence = .95

def student_df3_cdf(x):
    theta = math.atan(x/math.sqrt(3))
    return .5 + (theta + .5*math.sin(2*theta))/math.pi

left, right = 0., 16.
assert student_df3_cdf(left) < probability < student_df3_cdf(right)
for _ in range(65):
    mid = (left + right)/2
    if student_df3_cdf(mid) < probability:
        left = mid
    else:
        right = mid
critical = (left + right)/2
reference = (mean-critical*se,mean+critical*se)

def compare(a,b):
    error = max(abs(v-w) for v,w in zip(a,b,strict=True))
    assert error <= 5e-12
    return error

try:
    from scipy.stats import sem,t
except ModuleNotFoundError as error:
    stats = {"status":"missing_module","module":error.name}
else:
    assert abs(float(sem(x))-se) < 1e-14
    result = tuple(map(float,t.interval(confidence,n-1,loc=mean,scale=se)))
    stats = {"status":"passed","interval":result,"max_abs_error":compare(result,reference)}

try:
    from scipy.special import stdtrit
except ImportError as error:
    lower = {"status":"unavailable","module":error.name}
else:
    v = float(stdtrit(n-1,probability))
    interval = (mean-v*se,mean+v*se)
    lower = {"status":"passed_lower_level_not_stats","interval":interval,
             "critical_value":v,"abs_t_error":abs(v-critical),"max_abs_error":compare(interval,reference)}

print(json.dumps({"scipy":scipy.__version__,"input":x,"df":n-1,"confidence":confidence,
                  "mean":mean,"se":se,"independent_critical_value":critical,
                  "independent_interval":reference,"stats":stats,"special":lower},
                 sort_keys=True,separators=(",",":"),allow_nan=False))

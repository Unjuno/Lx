import sklearn
from sklearn.linear_model import LinearRegression
from math import isclose
model = LinearRegression().fit([[0.0],[1.0],[2.0]], [1.0,3.0,5.0])
pred = float(model.predict([[3.0]])[0])
assert sklearn.__version__ == "1.9.1"
assert isclose(float(model.coef_[0]),2.0) and isclose(float(model.intercept_),1.0)
assert isclose(pred,7.0)
print({"sklearn":sklearn.__version__,"slope":float(model.coef_[0]),"intercept":float(model.intercept_),"prediction":pred})

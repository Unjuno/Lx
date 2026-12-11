import numpy as np, sklearn
from sklearn.preprocessing import OneHotEncoder
X=np.array([["red"],["blue"],["red"]])
e=OneHotEncoder(sparse_output=False,handle_unknown="ignore").fit(X)
result=e.transform(np.array([["blue"],["red"],["green"]])).tolist()
assert result==[[1.,0.],[0.,1.],[0.,0.]], result
assert e.categories_[0].tolist()==["blue","red"]
print({"sklearn":sklearn.__version__,"onehot":result,"unknown":"zeros"})

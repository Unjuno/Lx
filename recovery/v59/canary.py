import numpy as np
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

train=np.array([["red"],["blue"],["red"],["blue"]])
measure_train=np.array([[0.],[0.],[1.],[1.]])
target=np.array([0,1,0,1])
test=np.array([["red"],["blue"],["red"],["blue"]])
measure_test=np.array([[2.],[2.],[3.],[3.]])
truth=np.array([0,1,1,1])

encode=OneHotEncoder(sparse_output=False,handle_unknown="ignore").fit(train)
X=np.column_stack((encode.transform(train),measure_train))
T=np.column_stack((encode.transform(test),measure_test))
assert encode.transform(np.array([["green"]])).tolist()==[[0.,0.]]
assert not set(map(tuple,X)) & set(map(tuple,T))
pred=DecisionTreeClassifier(max_depth=1,random_state=0).fit(X,target).predict(T)
correct=int(np.sum(pred==truth))
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
accuracy=float(accuracy_score(truth,pred))
assert pred.tolist()==[0,1,0,1] and correct==3 and accuracy==.75
cm=confusion_matrix(truth,pred,labels=[0,1]).tolist()
f1=float(f1_score(truth,pred))
assert cm==[[1,0],[1,2]] and abs(f1-.8)<1.e-12
print({"confusion":cm,"binary_f1":f1})
print({"train_rows":len(X),"held_out_rows":len(T),"predicted":pred.tolist(),"correct":correct,"accuracy":accuracy})

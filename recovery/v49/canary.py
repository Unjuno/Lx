from sklearn.tree import DecisionTreeClassifier
model = DecisionTreeClassifier(max_depth=1, random_state=0)
model.fit([[0.0], [1.0], [2.0], [3.0]], [0, 0, 1, 1])
report = model.predict([[0.5], [2.5]]).tolist()
assert report == [0, 1] and model.get_depth() == 1
print({"classifier": "DecisionTreeClassifier", "predictions": report, "depth": model.get_depth()})

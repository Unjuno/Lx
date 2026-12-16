"""A bounded polynomial-Ridge validation objective; test rows never select hyperparameters."""
from pathlib import Path
import json
import numpy as np
DATA=json.loads(Path(__file__).with_name("fixture.json").read_bytes())

def feature(rows,degree):
    return np.array([[x**k for k in range(1,degree+1)] for x,_ in rows],dtype=np.float64)

def learn(Ridge,data,degree,alpha):
    rows=data["train"]
    return Ridge(alpha=alpha,solver="svd").fit(feature(rows,degree),[y for _,y in rows])

def score(Ridge,data,degree,alpha):
    rows=data["validation"]
    pred=learn(Ridge,data,degree,alpha).predict(feature(rows,degree))
    return float(np.mean((pred-np.array([y for _,y in rows]))**2))

def finish(Ridge,data,degree,alpha):
    rows=data["test"]
    pred=learn(Ridge,data,degree,alpha).predict(feature(rows,degree))
    return {"test_prediction":pred.tolist(),"test_mse":float(np.mean((pred-np.array([y for _,y in rows]))**2))}

"""Intended genuine Optuna public workflow, blocked pending real dependency closure."""
from itertools import product
import json
import optuna
from sklearn.linear_model import Ridge
from objective import DATA,score,finish
if optuna.__version__!="4.3.0":
    raise RuntimeError("exact Optuna 4.3.0 required")

def fit_with_optuna(data):
    space=data["space"]
    samples=optuna.samplers.GridSampler(space,seed=data["seed"])
    study=optuna.create_study(direction="minimize",storage=optuna.storages.InMemoryStorage(),sampler=samples)
    def objective(trial):
        degree=trial.suggest_categorical("degree",space["degree"])
        alpha=trial.suggest_categorical("alpha",space["alpha"])
        return score(Ridge,data,degree,alpha)
    trial_count=len(space["degree"])*len(space["alpha"])
    study.optimize(objective,n_trials=trial_count,n_jobs=1,show_progress_bar=False)
    trials=[[t.params["degree"],t.params["alpha"],t.value] for t in study.trials
            if t.state==optuna.trial.TrialState.COMPLETE]
    want=set(product(space["degree"],space["alpha"]))
    if len(trials)!=trial_count or {tuple(x[:2]) for x in trials}!=want:
        raise RuntimeError("grid not complete or duplicates observed")
    p=study.best_params
    return {"trials":sorted(trials),"selected":[p["degree"],p["alpha"]],
            **finish(Ridge,data,p["degree"],p["alpha"])}

if __name__=="__main__":
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    print(json.dumps(fit_with_optuna(DATA),separators=(",",":"),allow_nan=False))

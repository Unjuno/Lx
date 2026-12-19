import json
try:
    import optuna
except Exception as error:
    print(json.dumps({"phase":"import","type":type(error).__name__,"missing":getattr(error,"name",None),
                      "message":str(error)[:220]},sort_keys=True,separators=(",",":")))
    raise SystemExit(1)

# The seed, grid, trial budget, objective and Optuna APIs are those of the old fixed example.
optuna.logging.set_verbosity(optuna.logging.CRITICAL)
study=optuna.create_study(sampler=optuna.samplers.GridSampler({"x":[0,1,2,3]},seed=4))
study.optimize(lambda t:(t.suggest_int("x",0,3)-2)**2,n_trials=4)
if study.best_value != 0 or study.best_params != {"x":2}:
    raise ValueError("legacy Optuna objective mismatch")
result={"case":"optuna","version":optuna.__version__,"best_params":study.best_params,
        "best_value":study.best_value,"trials":[{"x":q.params["x"],"v":q.value,"state":q.state.name} for q in study.trials]}
print(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False))

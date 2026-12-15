"""Offline LX: no replacement implementations and no network or host fallback."""
import json
import sys

X = [[1., -2.], [2., 1.], [3., 0.]]
W = [1.5, -.5]
B = [1., 0., 4.]


def objective(w, a, b):
    return ((a @ w - b) ** 2).sum() + (w[0] * w[1]) ** 2


def check(legacy, value, gradient):
    if (legacy, value, gradient) != ([2., 4.], 9.3125, [16.75, -3.25]):
        raise ValueError("gradient or objective mismatch")
    return dict(legacy=legacy, objective=value, gradient=gradient)


def probe(framework):
    stage = "import"
    try:
        if framework == "torch":
            import torch
            stage = "version"
            if str(torch.__version__) != "2.7.1+cpu" or torch.version.cuda is not None:
                raise ValueError("unexpected torch build")
            stage = "gradient"
            x = torch.tensor([[1., 2.], [3., 4.]], requires_grad=True)
            x.square().sum().backward()
            if x.grad.tolist() != [[2., 4.], [6., 8.]]:
                raise ValueError("legacy gradient mismatch")
            w = torch.tensor(W, requires_grad=True)
            loss = objective(w, torch.tensor(X), torch.tensor(B))
            loss.backward()
            result = check(x.grad[0].tolist(), loss.item(), w.grad.tolist())
        else:
            import jax
            import jaxlib
            import jax.numpy as jnp
            stage = "version"
            if (jax.__version__, jaxlib.__version__, jax.default_backend()) != ("0.5.3", "0.5.3", "cpu"):
                raise ValueError("unexpected JAX build")
            stage = "gradient"
            legacy = jax.jit(jax.grad(lambda x: jnp.sum(x*x)))(jnp.array([1., 2.]))
            value, grad = jax.value_and_grad(objective)(jnp.array(W), jnp.array(X), jnp.array(B))
            result = check(legacy.tolist(), value.item(), grad.tolist())
        return dict(state="PASS", **result)
    except Exception as error:
        trace = []
        cursor = error.__traceback__
        while cursor:
            frame = cursor.tb_frame
            name = frame.f_globals.get("__name__", "")
            if name != "__main__" and not name.startswith("importlib"):
                trace.append([name, cursor.tb_lineno])
            cursor = cursor.tb_next
        return dict(state="BLOCKED" if stage == "import" else "FAIL", stage=stage,
                    error=type(error).__name__, message=str(error)[:200],
                    missing=getattr(error, "name", None), trace=trace[-8:])


if __name__ == "__main__":
    print(json.dumps(dict(platform=sys.platform, python=sys.version.split()[0],
                          jax=probe("jax"), torch=probe("torch")),
                     sort_keys=True, separators=(",", ":")))

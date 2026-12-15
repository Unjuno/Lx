"""Exact legacy nested YAML and scientific scalar-type regression."""
import json
import sys
from zipimport import zipimporter

import yaml
assert yaml.__version__ == "6.0.4"
assert not yaml.__with_libyaml__
assert isinstance(yaml.__loader__,zipimporter) and yaml.__loader__.archive == DEPENDENCY

legacy = {"name":"job","steps":[{"run":"a","n":2},{"run":"b","ok":True}],"when":None,"ratio":0.5}

CONFIG = """run: "007"
solver:
  mode: "off"
  steps: 3
  damping: 0.125
  enabled: true
  baseline: null
  grid: [0, 0.5, 1.0]
  series: ["α", "yes"]
"""
expected = {"run":"007","solver":{"mode":"off","steps":3,"damping":0.125,"enabled":True,
            "baseline":None,"grid":[0,0.5,1.0],"series":["α","yes"]}}

def type_shape(value):
    if type(value) is dict:
        return {key:type_shape(inner) for key,inner in value.items()}
    if type(value) is list:
        return [type_shape(inner) for inner in value]
    return type(value).__name__

observed = yaml.safe_load(CONFIG)
assert observed == expected and type_shape(observed) == type_shape(expected)
for value in (legacy,observed):
    dumped = yaml.safe_dump(value,sort_keys=False,allow_unicode=True)
    restored = yaml.safe_load(dumped)
    assert restored == value and type_shape(restored) == type_shape(value)

try:
    yaml.safe_load("sample: !unknown_science_tag plain")
except yaml.constructor.ConstructorError:
    unknown = "ConstructorError"
else:
    raise AssertionError("safe_load accepted an unregistered tag")

out = {"legacy":legacy,"config":observed,"types":type_shape(observed),"unregistered_tag":unknown,
       "yaml":yaml.__version__,"libyaml":yaml.__with_libyaml__}
sys.stdout.write(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(",",":")))

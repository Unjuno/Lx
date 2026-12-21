"""Bounded PyYAML 6.0.3 schedule report with the standard LX named input/output."""
import hashlib
import json
import os
import re

import yaml


class UniqueSafeLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        if not isinstance(node, yaml.MappingNode):
            raise ValueError("mapping required")
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if type(key) is not str or key in result:
                raise ValueError("mapping key must be a unique string")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def calculate(raw):
    if yaml.__version__ != "6.0.3":
        raise ValueError("wrong PyYAML version")
    if not isinstance(raw, bytes) or not 0 < len(raw) <= 4096:
        raise ValueError("schedule input length")
    try:
        for token in yaml.scan(raw, Loader=UniqueSafeLoader):
            if isinstance(token, (yaml.AnchorToken, yaml.AliasToken, yaml.TagToken)):
                raise ValueError("anchors, aliases and explicit tags are outside this schema")
        doc = yaml.load(raw, Loader=UniqueSafeLoader)
    except yaml.YAMLError as err:
        raise ValueError("invalid schedule YAML") from err
    if type(doc) is not dict or set(doc) != {"schema", "plans"} or doc["schema"] != "lx.yaml.schedule/v1":
        raise ValueError("schedule schema")
    definitions = doc["plans"]
    if type(definitions) is not dict or not 1 <= len(definitions) <= 4:
        raise ValueError("plan limit")
    result = {}
    for name, records in definitions.items():
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,23}", name) or type(records) is not list or not 1 <= len(records) <= 16:
            raise ValueError("plan id or steps")
        minutes, energy, peak = 0, 0, 0
        for entry in records:
            if type(entry) is not dict or set(entry) != {"duration_min", "watts"}:
                raise ValueError("step fields")
            d, w = entry["duration_min"], entry["watts"]
            if type(d) is not int or not 1 <= d <= 1440 or type(w) is not int or not 0 <= w <= 500:
                raise ValueError("step units")
            minutes, energy, peak = minutes+d, energy+d*w, max(peak, w)
        result[name] = {"minutes": minutes, "watt_minutes": energy, "peak_watts": peak}
    dto = {
        "schema": "lx.yaml.schedule-result/v1",
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "version": yaml.__version__,
        "plans": result,
    }
    return (json.dumps(dto, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def run_named(mounted_input, fd_config):
    if yaml.__with_libyaml__ is not False:
        raise ValueError("only the vendored pure PyYAML backend is accepted")
    fds = json.loads(fd_config)
    if type(fds) is not dict or set(fds) != {"schedule-summary"} or type(fds["schedule-summary"]) is not int or fds["schedule-summary"] < 3:
        raise ValueError("named output descriptor")
    with open(mounted_input, "rb") as f:
        raw = f.read(4097)
    result = calculate(raw)
    if len(result) > 1024:
        raise ValueError("output length")
    fd = fds["schedule-summary"]
    sent = 0
    while sent < len(result):
        n = os.write(fd, result[sent:])
        if not 0 < n <= len(result)-sent:
            raise OSError("short named output")
        sent += n


if __name__ == "__main__":
    run_named("/work/input-schedule.bin", os.environ["L1_OUTPUT_FDS"])

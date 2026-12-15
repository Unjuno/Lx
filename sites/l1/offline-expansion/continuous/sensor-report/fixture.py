import json
from jinja2 import Environment
from markupsafe import escape

observations = [("probe <A>", [12, 16, 20]), ("probe & B", [1, 4, 7])]
rows = [(name, sum(v)//len(v), max(v)-min(v)) for name, v in observations]
report = Environment(autoescape=True).from_string(
    '<table>{% for name, mean, span in rows %}<tr><th>{{ name }}</th><td>{{ mean }}</td><td>{{ span }}</td></tr>{% endfor %}</table>'
).render(rows=rows)
# Direct API check independently of implicit Jinja escaping.
encoded = str(escape('<sensor & "A">'))
print(json.dumps({"report":report, "escaped":encoded}, sort_keys=True))

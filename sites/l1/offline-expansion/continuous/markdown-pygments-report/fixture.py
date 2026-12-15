import json
from importlib.metadata import version
from markdown_it import MarkdownIt
from pygments import lex
from pygments.lexers.sql import SqlLexer
from pygments.token import Error,Whitespace
versions={n:version(n) for n in ("markdown-it-py","pygments")}
assert versions=={"markdown-it-py":"4.3.0","pygments":"2.21.0"}
source=("# Sensor QA\n\n"
        "See [tile r2](./tiles/r2%20clean.csv).\n\n"
        "```sql\nSELECT AVG(temp) FROM sensor WHERE site = 'r2';\n```\n")
tokens=MarkdownIt("commonmark").parse(source)
inline=[t for t in tokens if t.type=="inline"]
fences=[t for t in tokens if t.type=="fence"]
assert len(fences)==1 and len(inline)==2
fence=fences[0]
parsed=dict(blocks=[t.type for t in tokens],heading=inline[0].content,
            prose=[dict(type=t.type,text=t.content,href=t.attrGet("href")) for t in inline[1].children],
            language=fence.info,body=fence.content)
raw=list(lex(fence.content,SqlLexer()))
assert "".join(v for _,v in raw)==fence.content and not any(k in Error for k,_ in raw)
lexer=dict(tokens=[[str(k),v] for k,v in raw if k not in Whitespace],roundtrip=True)
print(json.dumps(dict(versions=versions,parser=parsed,lexer=lexer),sort_keys=True))

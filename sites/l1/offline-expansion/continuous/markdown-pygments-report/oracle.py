import hashlib,json,sys
from pathlib import Path
blocks=["heading_open","inline","heading_close","paragraph_open","inline","paragraph_close","fence"]
prose=[("text","See ",None),("link_open","","./tiles/r2%20clean.csv"),("text","tile r2",None),("link_close","",None),("text",".",None)]
parser={"blocks":blocks,"heading":"Sensor QA","language":"sql","body":"SELECT AVG(temp) FROM sensor WHERE site = 'r2';\n",
        "prose":[dict(zip(("type","text","href"),t)) for t in prose]}
tok=[("Keyword","SELECT"),("Keyword","AVG"),("Punctuation","("),("Name","temp"),("Punctuation",")"),("Keyword","FROM"),
     ("Name","sensor"),("Keyword","WHERE"),("Name","site"),("Operator","="),("Literal.String.Single","'r2'"),("Punctuation",";")]
lexer={"roundtrip":True,"tokens":[["Token."+k,v] for k,v in tok]}
def check(r):
    assert r["versions"]=={"markdown-it-py":"4.3.0","pygments":"2.21.0"}
    assert r["parser"]==parser,"Markdown parse"
    assert r["lexer"]==lexer,"SQL lex"
expected=dict(versions={"markdown-it-py":"4.3.0","pygments":"2.21.0"},parser=parser,lexer=lexer)
if len(sys.argv)>1:
    r=json.loads(Path(sys.argv[1]).read_bytes())
    if "stdout" in r:
        b=r["stdout"].encode()
        assert r["guest_calls"]==1 and r["stop_observed"] and r["exit_code"]==0 and r["termination"] is None and not r["stderr"]
        assert len(b)==r["stdout_bytes"] and hashlib.sha256(b).hexdigest()==r["stdout_sha256"]
        r=json.loads(b)
    check(r)
for d in (dict(parser,language="python"),dict(parser,prose=prose[:-1])):
    try:check(dict(expected,parser=d))
    except AssertionError as e:assert str(e)=="Markdown parse"
    else:raise AssertionError("bad parser accepted")
for e in (dict(lexer,roundtrip=False),dict(lexer,tokens=lexer["tokens"][:-1])):
    try:check(dict(expected,lexer=e))
    except AssertionError as e:assert str(e)=="SQL lex"
    else:raise AssertionError("bad lexer accepted")
print("PASS: independent 7 Markdown blocks + heading/link/fence; 12 SQL tokens + lossless reconstruction; four bad controls")

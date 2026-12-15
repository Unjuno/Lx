import hashlib
import json
import sys

def verify(o):
    text = '<table><tr><th>probe &lt;A&gt;</th><td>16</td><td>8</td></tr><tr><th>probe &amp; B</th><td>4</td><td>6</td></tr></table>'
    assert o == {"report":text,"escaped":"&lt;sensor &amp; &#34;A&#34;&gt;"}
    return True

if __name__ == "__main__":
    record=json.load(open(sys.argv[1]))
    if "stdout" in record:
        assert (record["calls"],record["exit_code"],record["stderr"],record["termination"])==(1,0,"",None)
        assert hashlib.sha256(record["stdout"].encode()).hexdigest()==record["stdout_sha256"]
        record=json.loads(record["stdout"])
    print(verify(record))

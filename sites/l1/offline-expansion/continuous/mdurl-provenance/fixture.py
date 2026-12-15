import json
from importlib.metadata import version
import mdurl
assert version("mdurl")=="0.1.2"
raw='https://archive.example/data/β%20set/"A".csv?run=r2&note=%2F#温度'
parsed=mdurl.parse(raw,slashes_denote_host=True)
formatted=mdurl.format(parsed)
encoded=mdurl.encode(formatted)
parsed_encoded=mdurl.parse(encoded,slashes_denote_host=True)
fields=("protocol","slashes","auth","port","hostname","hash","search","pathname")
answer=dict(raw_roundtrip=formatted, encoded=encoded, encoded_roundtrip=mdurl.format(parsed_encoded),
            decoded_path=mdurl.decode(parsed_encoded.pathname),
            protected_query=mdurl.decode(parsed_encoded.search),
            query_component=mdurl.decode(parsed_encoded.search.split("note=",1)[1],mdurl.DECODE_COMPONENT_CHARS),
            fragment=mdurl.decode(parsed_encoded.hash))
print(json.dumps(dict(version=version("mdurl"),parts={k:getattr(parsed,k) for k in fields},answer=answer),sort_keys=True))

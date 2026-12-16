from pathlib import Path
ROWS=[
 ('probe','nominal',-2),('probe','nominal',0),('probe','nominal',2),
 ('probe','fault',None),('probe','?',5),('probe','?',None),
 ('train','fault',11),('train','fault',-4),('train','fault',None),
 ('train','calibration',0),('train','?',-1),('train','nominal',None)]
def make(rows=ROWS):
    lines=['@relation instrument_validation','@attribute split {probe,train}',
           '@attribute label {fault,nominal,calibration}','@attribute reading numeric','@data']
    lines.extend(f"{s},{label},{x if x is not None else '?'}" for s,label,x in rows)
    return ('\n'.join(lines)+'\n').encode('ascii')
if __name__=='__main__':Path('input.arff').write_bytes(make())

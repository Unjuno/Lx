"""Restore only genuine SVGwrite wheel metadata; no download or guest."""
import argparse,base64,csv,hashlib,io,zipfile
from email.parser import BytesParser
from pathlib import Path

WHEEL_SHA='bb6b2b5450f1edbfa597d924f9ac2dd099e625562e492021d7dd614f65f8a22d'
DONOR_SHA='9a9c86ea397a92cfd71cf67d1561a2e8b2aa1d3a2ed6d9b0fa549e1918c7a36a'
WHEEL_URL='https://files.pythonhosted.org/packages/84/15/640e399579024a6875918839454025bb1d5f850bb70d96a11eabb644d11c/svgwrite-1.4.3-py3-none-any.whl'
NAME='svgwrite-1.4.3.dist-info/METADATA'
sha=lambda data:hashlib.sha256(data).hexdigest()
p=argparse.ArgumentParser()
p.add_argument('donor',type=Path);p.add_argument('wheel',type=Path);p.add_argument('out',type=Path)
a=p.parse_args()
donor=a.donor.read_bytes();wheel=a.wheel.read_bytes()
assert sha(donor)==DONOR_SHA and sha(wheel)==WHEEL_SHA
with zipfile.ZipFile(io.BytesIO(wheel)) as w:
    data=w.read(NAME)
    msg=BytesParser().parsebytes(data)
    assert msg['Name'].lower()=='svgwrite' and msg['Version']=='1.4.3'
    record=w.read(NAME.rsplit('/',1)[0]+'/RECORD').decode('utf-8')
    rows=[x for x in csv.reader(io.StringIO(record)) if x[0]==NAME]
    assert rows==[[NAME,'sha256='+base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode('ascii').rstrip('='),str(len(data))]]
with zipfile.ZipFile(io.BytesIO(donor)) as src:
    names=src.namelist()
    assert len(names)==len(set(names)) and NAME not in names
    assert any(n.startswith(NAME.rsplit('/',1)[0]+'/') for n in names)
    if 'svgwrite/__init__.py' in names:
        with zipfile.ZipFile(io.BytesIO(wheel)) as w:
            assert src.read('svgwrite/__init__.py')==w.read('svgwrite/__init__.py')
    with zipfile.ZipFile(a.out,'x') as dst:
        for inf in src.infolist():
            dst.writestr(inf,src.read(inf))
        inf=zipfile.ZipInfo(NAME,(1980,1,1,0,0,0));inf.create_system=3;inf.external_attr=0o100444<<16
        dst.writestr(inf,data)
    with zipfile.ZipFile(a.out) as check:
        assert check.namelist()==names+[NAME] and check.read(NAME)==data
        for n in names:
            assert check.read(n)==src.read(n),n
print('wheel',WHEEL_SHA,'metadata',sha(data),len(data),'paired_zip',sha(a.out.read_bytes()))

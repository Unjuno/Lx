"""Independent pair-reader tests with an analytic nodal manufactured solution."""
import base64
from fractions import Fraction as F
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
from runpy import run_path
import struct
import unittest
from xml.etree import ElementTree as ET
import zlib

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "verify_fem_pair.py"
N = 8


def dumps(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def manufactured():
    h = F(1, N)
    axis = [i*h for i in range(N+1)]
    midpoints = [x+h/2 for x in axis[:-1]]
    heat = [[float(2*x*(1-x)+2*y*(1-y)+h*h) for x in midpoints] for y in midpoints]
    field = [[float(7+2*x-3*y+x*(1-x)*y*(1-y)) for x in axis] for y in axis]
    return dumps({"schema":"lx.portable-fem/v1","mode":"heat","heat":heat,"boundary":[7,2,-3]}), field


def make_fields(field):
    cells, flux = [], []
    for j in range(N):
        for i in range(N):
            p=(N+1)*j+i
            cells.extend(((p,p+1,p+N+1), (p+1,p+N+1,p+N+2)))
            sw,se,nw,ne = field[j][i], field[j][i+1], field[j+1][i], field[j+1][i+1]
            flux.extend(((-8*(se-sw),-8*(nw-sw),0), (-8*(ne-nw),-8*(ne-se),0)))
    return cells, flux


def vtu(field, cells, flux, *, bad_size=False):
    root=ET.Element("VTKFile",type="UnstructuredGrid",version="0.1",byte_order="LittleEndian",
                    compressor="vtkZLibDataCompressor")
    piece=ET.SubElement(ET.SubElement(root,"UnstructuredGrid"),"Piece",
                        NumberOfPoints="81",NumberOfCells="128")
    sections={tag:ET.SubElement(piece,tag) for tag in ("Points","Cells","PointData","CellData")}
    def store(section,name,dtype,symbol,values,nc=1):
        array=ET.SubElement(sections[section],"DataArray",Name=name,type=dtype,format="binary")
        if nc!=1:
            array.set("NumberOfComponents",str(nc))
        plain=struct.pack("<"+symbol*len(values),*values)
        compressed=zlib.compress(plain)
        count=len(plain)+int(bad_size and name=="heat_flux")
        array.text=(base64.b64encode(struct.pack("<4I",1,32768,count,len(compressed)))+
                    base64.b64encode(compressed)).decode("ascii")
    store("Points","Points","Float64","d",tuple(v for j in range(9) for i in range(9) for v in (i/8,j/8,0)),3)
    store("Cells","connectivity","Int64","q",tuple(k for cell in cells for k in cell))
    store("Cells","offsets","Int64","q",tuple(range(3,385,3)))
    store("Cells","types","Int32","i",(5,)*128)
    store("PointData","temperature","Float64","d",tuple(t for row in field for t in row))
    store("CellData","heat_flux","Float64","d",tuple(v for row in flux for v in row),3)
    return ET.tostring(root,encoding="utf-8")


def metrics(input_raw, artifact, field, flux):
    return {"schema":"lx.portable-fem-result/v1","mode":"heat",
            "input_sha256":sha256(input_raw).hexdigest(),"vtu_sha256":sha256(artifact).hexdigest(),
            "points":81,"triangles":128,"temperature":field,"l2_error":None,
            "flux_max":max(hypot(*item) for item in flux)}


class TestIndependentPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SCRIPT.is_file():
            raise AssertionError("independent FEM pair verifier is missing")
        cls.verify=staticmethod(run_path(str(SCRIPT))["verify"])

    def setUp(self):
        self.raw,self.temp=manufactured()
        self.cells,self.flux=make_fields(self.temp)
        self.vtu=vtu(self.temp,self.cells,self.flux)
        self.metrics=metrics(self.raw,self.vtu,self.temp,self.flux)

    def test_manufactured_temperature_and_three_flux_components(self):
        proof=self.verify(self.raw,dumps(self.metrics),self.vtu)
        self.assertEqual(proof["verified_nodes"],81)
        self.assertEqual(proof["verified_triangles"],128)
        self.assertEqual(proof["verified_flux_components"],384)
        self.assertEqual(proof["max_load_residual"],0.0)
        self.assertEqual(proof["max_flux_error"],0.0)

    def test_cross_format_signed_zero_remains_the_same_binary64(self):
        raw=dumps({"schema":"lx.portable-fem/v1","mode":"heat","heat":[[0]*8 for _ in range(8)],
                   "boundary":[0,0,0]})
        temp=[[0.0]*9 for _ in range(9)]
        temp[0][0]=-0.0
        cells,flux=make_fields(temp)
        output=vtu(temp,cells,flux)
        self.assertEqual(self.verify(raw,dumps(metrics(raw,output,temp,flux)),output)["max_load_residual"],0.0)
        other=[row.copy() for row in temp]
        other[0][0]=0.0
        changed=vtu(other,cells,flux)
        with self.assertRaises(ValueError):
            self.verify(raw,dumps(metrics(raw,changed,temp,flux)),changed)

    def test_rejects_bad_flux_even_when_pair_digest_matches(self):
        for component in (0,1,2):
            flux=self.flux.copy()
            row=list(flux[27]);row[component]+=0.01;flux[27]=tuple(row)
            changed=vtu(self.temp,self.cells,flux)
            m=metrics(self.raw,changed,self.temp,flux)
            with self.subTest(component=component),self.assertRaises(ValueError):
                self.verify(self.raw,dumps(m),changed)

    def test_rejects_wrong_mesh_or_field_not_just_digest(self):
        cells=self.cells.copy()
        cells[:2]=[(0,1,10),(0,9,10)]  # Same counts/geometry; wrong diagonal.
        changed=vtu(self.temp,cells,self.flux)
        with self.assertRaises(ValueError):
            self.verify(self.raw,dumps(metrics(self.raw,changed,self.temp,self.flux)),changed)
        temp=[row[:] for row in self.temp]
        temp[7][6]+=0.01
        changed=vtu(temp,self.cells,self.flux)
        with self.assertRaises(ValueError):
            self.verify(self.raw,dumps(metrics(self.raw,changed,self.temp,self.flux)),changed)
        broken=vtu(self.temp,self.cells,self.flux,bad_size=True)
        with self.assertRaises(ValueError):
            self.verify(self.raw,dumps(metrics(self.raw,broken,self.temp,self.flux)),broken)

    def test_rejects_wrong_result_identity_and_peak_flux(self):
        for patch in ({"vtu_sha256":"0"*64},{"input_sha256":"0"*64},{"l2_error":0.0},
                      {"flux_max":self.metrics["flux_max"]+0.1},{"points":80}):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                self.verify(self.raw,dumps(dict(self.metrics,**patch)),self.vtu)

    def test_rejects_agreeing_artifacts_with_wrong_heat_equation(self):
        wrong=[row[:] for row in self.temp]
        wrong[4][4]+=0.01
        cells,flux=make_fields(wrong)
        altered=vtu(wrong,cells,flux)
        with self.assertRaises(ValueError):
            self.verify(self.raw,dumps(metrics(self.raw,altered,wrong,flux)),altered)


if __name__=="__main__":
    unittest.main()

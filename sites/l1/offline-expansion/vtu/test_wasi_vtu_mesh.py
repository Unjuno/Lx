import unittest
import xml.dom.minidom as dom

from wasi_vtu_mesh import read_vtu, write_vtu, SAMPLE, OLD_SAMPLE


class VtuMeshTests(unittest.TestCase):
    def test_exact_exchange_and_independent_wire_read(self):
        for mesh in (SAMPLE,OLD_SAMPLE):
            with self.subTest(n=len(mesh['points'])):
                raw=write_vtu(mesh)
                self.assertEqual(read_vtu(raw),mesh)
                doc=dom.parseString(raw)
                piece=doc.getElementsByTagName('Piece')[0]
                self.assertEqual(int(piece.getAttribute('NumberOfPoints')),len(mesh['points']))
                self.assertEqual(int(piece.getAttribute('NumberOfCells')),len(mesh['triangles']))
                def values(parent,name=None):
                    out=[]
                    for a in piece.getElementsByTagName(parent)[0].getElementsByTagName('DataArray'):
                        if name is None or a.getAttribute('Name')==name:
                            out.extend(n.data for n in a.childNodes if n.nodeType==n.TEXT_NODE)
                    return ' '.join(out).split()
                self.assertEqual(list(map(float,values('Points'))),sum(mesh['points'],[]))
                self.assertEqual(list(map(int,values('Cells','connectivity'))),sum(mesh['triangles'],[]))
                self.assertEqual(list(map(int,values('Cells','offsets'))),
                                 [3*(i+1) for i in range(len(mesh['triangles']))])
                self.assertEqual(list(map(int,values('Cells','types'))),[5]*len(mesh['triangles']))
                self.assertEqual(list(map(float,values('PointData','temperature'))),mesh['point_data']['temperature'])
                if mesh['cell_data']:
                    self.assertEqual(list(map(float,values('CellData','pressure'))),mesh['cell_data']['pressure'])

    def test_legacy_float64_asci_vtu_independent_writer(self):
        raw=b"""<?xml version='1.0'?>
<VTKFile type='UnstructuredGrid' version='0.1' byte_order='LittleEndian'>
<!-- Independent writer: Int64 rather than Int32 -->
<UnstructuredGrid><Piece NumberOfPoints='3' NumberOfCells='1'>
<Points><DataArray Name='Points' NumberOfComponents='3' type='Float64' format='ascii'>
0 0 0  1 0 0  0 1 0</DataArray></Points>
<Cells><DataArray Name='connectivity' type='Int64' format='ascii'>0 1 2</DataArray>
<DataArray Name='offsets' type='Int64' format='ascii'>3</DataArray>
<DataArray Name='types' type='UInt8' format='ascii'>5</DataArray></Cells>
<PointData><DataArray Name='temperature' type='Float64' format='ascii'>1 2 3</DataArray></PointData>
</Piece></UnstructuredGrid></VTKFile>"""
        self.assertEqual(read_vtu(raw),OLD_SAMPLE)

    def test_bad_wire_input_is_rejected_not_normalized(self):
        clean=write_vtu(SAMPLE)
        edits=[(b'0 1 2 0 2 3',b'0 1 2 0 2 7'),(b'0 1 2 0 2 3',b'0 1 2 0 2 2'),
               (b'>3 6<',b'>3 3<'),(b'>5 5<',b'>5 9<'),(b'Name="pressure"',b'Name="temperature !"'),
               (b'>8.0 13.0<',b'>8.0<'),(b'>8.0 13.0<',b'>nan 13.0<'),
               (b'NumberOfPoints="4"',b'NumberOfPoints="5"'),(b'format="ascii"',b'format="binary"'),
               (b'</PointData>',b'<FieldData /></PointData>'),
               (b'<UnstructuredGrid>',b'<!DOCTYPE x><UnstructuredGrid>')]
        for a,b in edits:
            self.assertIn(a,clean)
            with self.subTest(edit=a):
                with self.assertRaises(ValueError):
                    read_vtu(clean.replace(a,b,1))
        for raw in (b'',clean[:-14],b' '*262145):
            with self.assertRaises(ValueError):
                read_vtu(raw)

    def test_writer_does_not_drop_unsupported_fields(self):
        for change in (
          {'triangles':[[0,0,1]]},
          {'triangles':[[0,1,4]]},
          {'points':[[0,0,float('nan')]]},
          {'point_data':{'temperature':[1.0]}},
          {'cell_data':{'pressure':[1.0,True]}},
          {'field_data':{'anything':[1.0]}},
        ):
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    write_vtu({**SAMPLE,**change})


if __name__=='__main__':
    unittest.main()

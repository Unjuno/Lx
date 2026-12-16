"""Independent GDAL/VRT Float32 GeoTIFF generator."""
from pathlib import Path
from struct import pack
import subprocess
import sys
import tempfile

N=-9999.0
BASE=[
  [N,N,0,N,-10000,N,1,2],
  [N,N,0,0,-9998,N,3,4],
  [16777216,16777218,1,2,-1.5,1.5,N,4],
  [N,N,2,N,N,N,N,N],
  [7.25,2.25,N,N,4,3,2,1],
  [6.25,4.25,N,N,0,-1,-2,-3],
]


def build(path,rows=BASE,west=-123.5,north=48.125,dx=.25,dy=.125):
    w,h=len(rows[0]),len(rows)
    with tempfile.TemporaryDirectory() as sandbox:
        root=Path(sandbox)
        (root/"data.raw").write_bytes(pack("<"+"f"*(h*w),*(x for row in rows for x in row)))
        (root/"grid.vrt").write_text(
            f'<VRTDataset rasterXSize="{w}" rasterYSize="{h}"><SRS dataAxisToSRSAxisMapping="2,1">'
            f'EPSG:4326</SRS><GeoTransform>{west},{dx},0,{north},0,{-dy}</GeoTransform>'
            '<VRTRasterBand dataType="Float32" band="1" subClass="VRTRawRasterBand">'
            '<NoDataValue>-9999</NoDataValue><SourceFilename relativeToVRT="1">data.raw</SourceFilename>'
            f'<ImageOffset>0</ImageOffset><PixelOffset>4</PixelOffset><LineOffset>{w*4}</LineOffset>'
            '<ByteOrder>LSB</ByteOrder></VRTRasterBand></VRTDataset>')
        subprocess.run(["gdal_translate","-q","-of","GTiff","-co","COMPRESS=DEFLATE","-co","PREDICTOR=1",
                        "-co","BLOCKYSIZE=2",str(root/"grid.vrt"),str(path)],check=True,timeout=8)


if __name__=="__main__":
    build(Path(sys.argv[1]))

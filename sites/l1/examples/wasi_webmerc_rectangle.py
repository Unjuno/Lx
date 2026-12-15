"""EPSG:4326 lon/lat -> EPSG:3857 x/y plus planar AABB overlap.

Two bounded legacy LX operations, not pyproj/PROJ/Shapely APIs.
"""
import json
import math

# WGS 84 semimajor axis in meters, used as the sphere radius by EPSG:3857.
WGS84_A=6378137.0
# Deliberately restricted to the square web map, not beyond-pole behavior.
MAX_LATITUDE=85.0511287798066

def forward_3857(longitude,latitude):
    """WGS84 longitude first, independent of EPSG:4326's native axis order."""
    if (type(longitude) not in (int,float) or type(latitude) not in (int,float)
        or not -180<=longitude<=180 or not -MAX_LATITUDE<=latitude<=MAX_LATITUDE):
        raise ValueError('expected finite longitude/latitude in bounded web-map domain')
    lam=math.radians(longitude)
    phi=math.radians(latitude)
    return WGS84_A*lam,WGS84_A*math.asinh(math.tan(phi))

def rectangle_intersection_area(a,b):
    """Axis-aligned Cartesian bounding boxes ordered xmin,ymin,xmax,ymax."""
    for box in (a,b):
        if (not isinstance(box,(tuple,list)) or len(box)!=4
            or any(type(x) not in (int,float) or not -1e100<=x<=1e100 for x in box)
            or box[0]>box[2] or box[1]>box[3]):
            raise ValueError('invalid Cartesian rectangle bounds')
    width=max(0.,min(a[2],b[2])-max(a[0],b[0]))
    height=max(0.,min(a[3],b[3])-max(a[1],b[1]))
    return width*height

if __name__=='__main__':
    easting,northing=forward_3857(1,0)
    area=rectangle_intersection_area((0,0,2,2),(1,1,3,3))
    reference=forward_3857(2,49)
    print(json.dumps({
        'source_crs':'EPSG:4326','target_crs':'EPSG:3857','axis_order':'longitude,latitude',
        'input_degrees':[1,0],'xy_m':[easting,northing],'rectangle_overlap_area':area,
        'non_equatorial_control':{'input_degrees':[2,49],'xy_m':[round(v,8) for v in reference]},
        'scope':'bounded_spherical_web_mercator_and_planar_rectangle'
    },sort_keys=True,separators=(',',':'),allow_nan=False))

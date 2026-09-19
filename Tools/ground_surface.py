"""One shared piecewise-planar ground for terrain and every road/paving overlay.
Clipping to the same triangles guarantees overlays cannot cross the ground.
"""
import math
import numpy as np
from shapely.geometry import Polygon,box
from shapely.strtree import STRtree

class GroundSurface:
    def __init__(self, xmin,xmax,depth,sampler,spacing=8):
        self.spacing=spacing;self.xmin=xmin;self.xmax=xmax;self.depth=depth
        self.polys=[];self.planes=[];self.cells={}
        for ix in range(math.floor(xmin/spacing),math.ceil(xmax/spacing)):
            x0=max(xmin,ix*spacing);x1=min(xmax,(ix+1)*spacing)
            for iz in range(math.ceil(depth/spacing)):
                z0=iz*spacing;z1=min(depth,z0+spacing)
                p=np.array([[x0,z0],[x0,z1],[x1,z1],[x1,z0]])
                y=np.array([sampler(x,z) for x,z in p])
                ids=[]
                for inds in [[0,1,2],[0,2,3]]:
                    q=p[inds];plane=np.linalg.solve(np.c_[q,np.ones(3)],y[inds])
                    ids.append(len(self.polys));self.polys.append(Polygon(q));self.planes.append(plane)
                self.cells[ix,iz]=(ids,x0,x1,z0,z1)
        self.tree=STRtree(self.polys)

    def height(self,x,z):
        x=float(np.clip(x,self.xmin,self.xmax-1e-7));z=float(np.clip(z,0,self.depth-1e-7))
        ix=math.floor(x/self.spacing);iz=math.floor(z/self.spacing)
        ids,x0,x1,z0,z1=self.cells[ix,iz]
        i=ids[0 if (z-z0)/(z1-z0)>=(x-x0)/(x1-x0) else 1]
        a,b,c=self.planes[i];return float(a*x+b*z+c)

    def surface(self, mesh, geometry, color, emit, lift=0, height_override=None):
        if geometry.is_empty:return
        for index in self.tree.query(geometry,predicate='intersects'):
            p=self.polys[index].intersection(geometry)
            if p.area<1e-6:continue
            a,b,c=self.planes[index]
            h=height_override or (lambda x,z,a=a,b=b,c=c:a*x+b*z+c+lift)
            emit(mesh,p,h,color)

def close_surface_edges(mesh,drop=.045):
    """Seal the thin raised road edge to the ground; suppress a sky-coloured seam.
    Internal shared edges cancel by position, independently of normal/UV seams.
    """
    edges={}
    for k in range(0,len(mesh.indices),3):
        ids=mesh.indices[k:k+3]
        for a,b in [(ids[0],ids[1]),(ids[1],ids[2]),(ids[2],ids[0])]:
            va=mesh.vertices[a];vb=mesh.vertices[b]
            aa=tuple(round(v,5) for v in va[:3]);bb=tuple(round(v,5) for v in vb[:3])
            key=tuple(sorted((aa,bb)))
            if key in edges:edges.pop(key)
            else:edges[key]=(va,vb)
    for va,vb in edges.values():
        a=np.array(va[:3]);b=np.array(vb[:3]);aa=a.copy();bb=b.copy();aa[1]-=drop;bb[1]-=drop
        mesh.quad(a,aa,bb,b,va[6:10])
    return len(edges)

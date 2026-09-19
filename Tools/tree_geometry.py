"""Two compact, smooth broadleaf tree meshes, bounded to the original 3.2m radius."""
import math
import numpy as np
from unity_serialization import Mesh


def tree_mesh(detail):
    m = Mesh()

    def branch(a,b,r0,r1,sides=6):
        a,b=np.array(a,float),np.array(b,float)
        direction=(b-a)/np.linalg.norm(b-a)
        tangent=np.cross(direction, [0,0,1]);tangent/=np.linalg.norm(tangent)
        bitangent=np.cross(tangent,direction)
        length=np.linalg.norm(b-a)
        for j in range(sides):
            aa=j*math.tau/sides;bb=(j+1)*math.tau/sides
            u=math.cos(aa)*tangent+math.sin(aa)*bitangent
            v=math.cos(bb)*tangent+math.sin(bb)*bitangent
            m.quad(a+u*r0,b+u*r1,b+v*r1,a+v*r0,(.40,.32,.23,0),
                   [(j/sides,0),(j/sides,length),((j+1)/sides,length),((j+1)/sides,0)])

    branch((0,0,0),(0,5.6,0),.20,.105,8 if detail else 5)
    if detail:
        for angle in [0,1.7,3.1,4.7]:
            branch((0,2.7,0),(1.5*math.cos(angle),5.0,1.5*math.sin(angle)),.085,.035,5)

    def crown(center,radii,rings,sectors,phase):
        center=np.array(center);radii=np.array(radii)
        def vertex(i,j):
            lat=math.pi*i/rings;theta=math.tau*j/sectors
            u=np.array([math.sin(lat)*math.cos(theta),math.cos(lat),math.sin(lat)*math.sin(theta)])
            ripple=1+.045*math.sin(theta*3+phase)*math.sin(lat)**2
            point=center+u*radii*ripple
            normal=u/radii;normal/=np.linalg.norm(normal)
            shade=.86+.10*u[1]+.04*math.sin(theta*2+phase)
            colour=(.26*shade,.43*shade,.18*shade,0)
            return point,normal,colour
        for i in range(rings):
            for j in range(sectors):
                a=vertex(i,j);b=vertex(i+1,j);c=vertex(i+1,j+1);d=vertex(i,j+1)
                for triple in [(a,c,b),(a,d,c)]:
                    if np.linalg.norm(np.cross(triple[1][0]-triple[0][0],triple[2][0]-triple[0][0])) < 1e-8:continue
                    # Ensure outward winding independently of latitude ordering.
                    if np.dot(np.cross(triple[1][0]-triple[0][0],triple[2][0]-triple[0][0]),sum(t[1] for t in triple)) < 0:
                        triple=(triple[0],triple[2],triple[1])
                    start=len(m.vertices)
                    for p,n,c in triple:m.vertices.append([*p,*n,*c,p[0],p[1]])
                    m.indices.extend([start,start+1,start+2])
    if detail:
        crown((0,6.1,0),(2.45,2.9,2.35),7,12,0)
        for j,angle in enumerate([.3,1.9,3.6,5.0]):
            crown((1.55*math.cos(angle),5.4+(j%2)*.55,1.55*math.sin(angle)),(1.38,1.85,1.38),4,8,angle)
    else:
        crown((0,6.0,0),(2.9,3.0,2.75),5,8,0)
    return m

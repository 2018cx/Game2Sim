"""Convert Clearpath Dingo-D's original metric Collada nodes to Bullet OBJ."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
def convert(source, dest):
    root=ET.parse(source).getroot()
    ns={"c":root.tag.split("}")[0][1:]}
    def all_(x,path): return x.findall(path,ns)
    def one(x,path): return x.find(path,ns)
    def numbers(x): return [float(v) for v in x.text.split()]
    geometry={g.attrib["id"]:one(g,"c:mesh") for g in all_(root,".//c:geometry")}
    offset=1
    with open(dest,"w") as f:
        f.write("# Clearpath Robotics Inc. (2021), BSD-3-Clause; see LICENSE.\n")
        f.write("mtllib diff_chassis.mtl\n")
        for node in all_(root,".//c:visual_scene/c:node"):
            inst=one(node,"c:instance_geometry")
            mesh=geometry[inst.attrib["url"][1:]]
            m=numbers(one(node,"c:matrix"))
            verts=one(mesh,"c:vertices")
            pos=one(verts,"c:input").attrib["source"][1:]
            src=next(s for s in all_(mesh,"c:source") if s.attrib["id"]==pos)
            vals=numbers(one(src,"c:float_array"))
            for i in range(0,len(vals),3):
                v=vals[i:i+3]+[1]
                xyz=[sum(a*b for a,b in zip(m[j:j+4],v)) for j in (0,4,8)]
                f.write("v "+" ".join(format(x,".8g") for x in xyz)+"\n")
            for tri in all_(mesh,"c:triangles"):
                material=tri.attrib["material"]
                f.write(f"usemtl {material}\n")
                inputs={c.attrib["semantic"]:int(c.attrib["offset"]) for c in all_(tri,"c:input")}
                stride=1+max(inputs.values())
                p=[int(x) for x in one(tri,"c:p").text.split()][inputs["VERTEX"]::stride]
                for i in range(0,len(p),3):
                    f.write("f "+" ".join(str(j+offset) for j in p[i:i+3])+"\n")
            offset+=len(vals)//3
if __name__=="__main__": convert(*map(Path,sys.argv[1:]))

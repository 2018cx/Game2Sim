"""Native UFACTORY xArm6 + native LEAP Hand 16 actuators; no mock jaws."""
from pathlib import Path
import hashlib,os,tempfile,urllib.request
import xml.etree.ElementTree as ET
import pybullet_data
PIN='150bc3d4b61fd6619193ba5a8ef209f3609ced89'
UPSTREAM='https://raw.githubusercontent.com/leap-hand/LEAP_Hand_Sim/'+PIN+'/assets/leap_hand/'
OPEN=(.0671402,.43351926,.33402069,1.40807302,0.,.1,0.,0.,0.,.1,0.,0.,.43905554,1.51726947,1.30287678,1.57502113)
CLOSED=(.11015766,.51577344,.78456531,1.81230811,0.,.1,0.,0.,0.,.1,0.,0.,.71411834,.99047481,1.04834637,1.44010587)
# Narrower native opposition pose, calibrated from the official CAD,
# for the small physical handle shapes, not changing geometry or scale.
CLOSED_NARROW=(.156472,.569973,.994273,1.611899,0.,.1,0.,0.,0.,.1,0.,0.,.953375,.673611,1.016272,.929296)
# Offline source-CAD centroid calibration only; contact and arm reach need pilots.
# Palm -Z points toward task; native palm has positive Z rear face, -X wrist edge.
TCP=(-.016,.005,-.080)
def sources():
    default=Path(tempfile.gettempdir())/('game2sim-leap-'+PIN)
    p=Path(os.environ.get('GAME2SIM_NATIVE_LEAP_ASSETS',str(default)))
    p.mkdir(exist_ok=True,parents=True)
    for line in (Path(__file__).parent/'leap_sha256.txt').read_text().splitlines():
        digest,name=line.split()
        if not name.startswith('leap_hand/'):continue
        name=name.split('/',1)[1];q=p/name
        if not q.exists():
            with urllib.request.urlopen(UPSTREAM+name,timeout=90) as r: data=r.read()
            if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('native source mismatch '+name)
            q.write_bytes(data)
        if hashlib.sha256(q.read_bytes()).hexdigest()!=digest:raise ValueError('native source mismatch '+name)
    return p
def assembly():
    from env.xarm_inertia import project_inertias
    arm_path=Path(pybullet_data.getDataPath())/'xarm/xarm6_robot.urdf'
    palm_path=sources()/'robot.urdf'
    arm=ET.parse(arm_path).getroot(); hand=ET.parse(palm_path).getroot()
    for root,src in ((arm,arm_path),(hand,palm_path)):
        for e in root.iter('mesh'):
            path=(src.parent/e.attrib['filename'].removeprefix('package://')).resolve()
            if not path.is_file():raise FileNotFoundError(path)
            e.set('filename',str(path))
    project_inertias(arm);project_inertias(hand)
    for tag in ('link','joint'):
        for e in arm.findall(tag):
            if e.get('name') in ('world','world_joint'):arm.remove(e)
    # 30mm metal plate adapter occupies the genuine rear palm mounting region,
    # rather than invisible remote offset. Native palm dorsal face is +Z.
    arm.append(ET.fromstring('''<link name="tool_flange_adapter">
      <inertial><origin xyz="0 0 .015"/><mass value=".09"/><inertia ixx=".000023" ixy="0" ixz="0" iyy=".000023" iyz="0" izz=".000035"/></inertial>
      <visual><origin xyz="0 0 .015"/><geometry><cylinder radius=".028" length=".030"/></geometry><material name="adapter_metal"><color rgba=".56 .58 .61 1"/></material></visual>
      <collision><origin xyz="0 0 .015"/><geometry><cylinder radius=".028" length=".030"/></geometry></collision></link>'''))
    arm.append(ET.fromstring('<joint name="mechanical_flange_adapter" type="fixed"><parent link="link6"/><child link="tool_flange_adapter"/><origin xyz="0 0 0"/></joint>'))
    # Palm rotation maps source -Z to flange +Z. Mount on rear palm,
    # not the exposed finger bases; palm rear face is ~+11mm.
    arm.append(ET.fromstring('<joint name="mounted_leap_hand" type="fixed"><parent link="tool_flange_adapter"/><child link="leap_palm_lower"/><origin xyz=".065 -.04 .043" rpy="3.141592653589793 0 0"/></joint>'))
    for e in hand:
        if e.tag not in ('link','joint','material'):continue
        if e.tag in ('link','joint'):e.set('name','leap_'+e.get('name'))
        for a in list(e.findall('parent'))+list(e.findall('child')):
            a.set('link','leap_'+a.get('link'))
        arm.append(e)
    arm.append(ET.fromstring('<link name="leap_grasptarget"><inertial><mass value="0"/><inertia ixx="0" ixy="0" ixz="0" iyy="0" iyz="0" izz="0"/></inertial></link>'))
    arm.append(ET.fromstring(f'<joint name="leap_tcp" type="fixed"><parent link="leap_palm_lower"/><child link="leap_grasptarget"/><origin xyz="{TCP[0]} {TCP[1]} {TCP[2]}" rpy="3.141592653589793 0 0"/></joint>'))
    arm.set('name','xarm6_industrial_arm_native_leap16')
    f=tempfile.NamedTemporaryFile(prefix='car-xarm6-leap-',suffix='.urdf',delete=False);f.close()
    ET.ElementTree(arm).write(f.name,encoding='utf-8',xml_declaration=True)
    return Path(f.name)

if __name__=="__main__":
    print("Verified native LEAP assets:",sources())

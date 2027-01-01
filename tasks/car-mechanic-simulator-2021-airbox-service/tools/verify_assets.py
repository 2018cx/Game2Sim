"""Verify exact upstream Panda runtime assets against the revision's manifest."""
import hashlib,importlib.metadata,json
from pathlib import Path
import pybullet_data

root=Path(pybullet_data.getDataPath())/"franka_panda"
spec=json.loads((Path(__file__).resolve().parents[1]/"PANDA_ASSETS.json").read_text())
assert importlib.metadata.version("pybullet")=="3.2.7"
got={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
     for p in root.rglob("*") if p.is_file()}
assert got==spec["files_sha256"],"installed Panda URDF/mesh/license inventory differs"
print(f"PASS: {len(got)} original files, PyBullet 3.2.7, exact SHA-256 matches")

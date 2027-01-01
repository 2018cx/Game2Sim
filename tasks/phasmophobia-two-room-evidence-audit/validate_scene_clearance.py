"""Check all retained physics frames for intersections with protruding scenery."""
import argparse
import json
from pathlib import Path

import numpy as np
from env.physics import FieldRobot
from env.render import load

DECOR = ("room_wall_half_", "door_post_", "door_lintel_", "drawer_", "handle_",
         "lamp_", "sofa_", "kit_brass_", "skirting_", "curtain_", "window_",
         "mullion_", "room_sign_", "kit_sign")
AUDIT_MARGIN = 0.10
PENETRATION_LIMIT = -0.001


def audit(path):
    seed = int(path.name[4:6])
    robot = FieldRobot(seed)
    m, d, mj = robot.model, robot.data, robot.mj
    try:
        fixtures = np.array([i for i, name in robot.geoms.items()
                             if name and name.startswith(DECOR)])
        moving = np.array([i for i in range(m.ngeom)
                           if m.geom_bodyid[i] > 0 and m.geom_contype[i] != 0])
        assert len(fixtures) > 30 and len(moving) == 29
        half = m.geom_size[fixtures].copy()
        is_cylinder = m.geom_type[fixtures] == mj.mjtGeom.mjGEOM_CYLINDER
        assert np.all(is_cylinder | (m.geom_type[fixtures] == mj.mjtGeom.mjGEOM_BOX))
        assert np.allclose(d.geom_xmat[fixtures], np.eye(3).ravel(), atol=1e-8)
        half[is_cylinder] = half[is_cylinder][:, [0, 0, 1]]
        radius = m.geom_rbound[moving]
        rows = load(path)
        assert rows
        checked = 0
        minimum = AUDIT_MARGIN
        closest = None
        for row in rows:
            d.qpos[:] = row["qpos"]
            mj.mj_kinematics(m, d)
            # Safe broad phase: actual moving hull is inside its bounding sphere;
            # axis-aligned static geometry is inside its AABB, even for cylinders.
            delta = d.geom_xpos[moving, None, :] - d.geom_xpos[fixtures][None, :, :]
            outside = np.maximum(np.abs(delta) - half[None, :, :], 0)
            candidate = np.sum(outside**2, axis=-1) < (radius[:, None] + AUDIT_MARGIN)**2
            for i, j in np.argwhere(candidate):
                a, b = int(moving[i]), int(fixtures[j])
                distance = float(mj.mj_geomDistance(m, d, a, b, AUDIT_MARGIN, None))
                checked += 1
                if distance < minimum:
                    minimum = distance
                    closest = {"t": row["t"], "moving": robot.geoms[a], "fixture": robot.geoms[b]}
            event_contacts = row["contacts"]
            assert not any("lamp_" in str(pair) for pair in event_contacts), (path.name, row["t"])
        assert minimum >= PENETRATION_LIMIT, (path.name, minimum, closest)
        summary = {"record": path.name, "sampled_frames": len(rows), "moving_hulls": len(moving),
                   "fixtures": len(fixtures), "exact_candidate_checks": checked,
                   "min_clearance_capped_m": round(minimum, 6), "closest": closest}
        print(summary, flush=True)
        return summary
    finally:
        robot.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("records", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--partial", action="store_true", help="debug a subset; not publication evidence")
    args = p.parse_args()
    paths = sorted(args.records.glob("*.jsonl.gz"))
    assert args.partial or len(paths) == 17, len(paths)
    result = [audit(path) for path in paths]
    args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()

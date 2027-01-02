"""Measure every actual Bullet solver step without changing trial or task state."""
import json, math, os, runpy, sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]
model = os.environ["GAME2SIM_MODEL"]
folder = root / "tasks" / model
scripts = root / "skills/game2sim/scripts"
sys.path[:0] = [str(folder), str(scripts)]
from env.factory import Factory, HZ
from env.panda import ARM, MAX_NATIVE
CAPS = (87.,)*4+(12.,)*3 if model=="factorio-belt-budget" else (50.,50.,32.,32.,32.,20.)
OEM_SPEED = (float(MAX_NATIVE),)*len(ARM)
assert len(CAPS)==len(ARM) and HZ==240
path = Path(os.environ["GAME2SIM_OEM_RECEIPT"])
call, close = Factory.call, Factory.close
count = 0
if loss_record := os.environ.get("GAME2SIM_OEM_LOSS_RAW"):
    from env import trial
    original_run = trial.run
    def capture_loss(plan, seed, rules_off=(), recording=None, frame_sink=None):
        assert plan=="all_gears" and seed==41 and not rules_off and recording is None
        return original_run(plan, seed, rules_off, Path(loss_record), frame_sink)
    trial.run = capture_loss

def measured(self, function, *args, **kwargs):
    result = call(self, function, *args, **kwargs)
    if function != "stepSimulation":
        return result
    assert hasattr(self, "robot")
    if not hasattr(self, "_oem_audit"):
        self._oem_audit = {"solver_ticks": 0, "arm_motion_ticks": 0,
                           "max_motor_Nm": [0.] * len(ARM), "max_abs_rad_s": [0.] * len(ARM),
                           "force_overruns": [0] * len(ARM), "speed_overruns": [0] * len(ARM),
                           "finger_max_abs_m_s": [0.] * 2, "finger_speed_overruns": [0] * 2}
    audit = self._oem_audit
    states = self.robot.joints()
    assert len(states) == len(ARM)+2
    audit["solver_ticks"] += 1
    audit["arm_motion_ticks"] += int(self.steps > 0)
    for i, state in enumerate(states[:len(ARM)]):
        torque, speed = abs(float(state[3])), abs(float(state[1]))
        assert math.isfinite(torque) and math.isfinite(speed)
        audit["max_motor_Nm"][i] = max(audit["max_motor_Nm"][i], torque)
        audit["max_abs_rad_s"][i] = max(audit["max_abs_rad_s"][i], speed)
        audit["force_overruns"][i] += int(torque > CAPS[i] + 1e-8)
        audit["speed_overruns"][i] += int(speed > OEM_SPEED[i] + 1e-8)
    for i, state in enumerate(states[-2:]):
        speed=abs(float(state[1]))
        audit["finger_max_abs_m_s"][i] = max(audit["finger_max_abs_m_s"][i], speed)
        audit["finger_speed_overruns"][i] += int(speed > .05+1e-8)
    return result

def finish(self):
    global count
    audit = self._oem_audit
    assert audit["solver_ticks"] == self.steps + 36 and audit["arm_motion_ticks"] == self.steps
    limit = [self.call("getJointInfo", self.tool, i)[10:12] for i in ARM]
    count += 1
    out = {**audit, "seed": self.seed, "run_order": count, "completed": self.game.completed,
           "timed_out": self.game.timed_out, "benchmark_score": self.game.score,
           "ended_sim_s": self.game.t, "source_score": self.game.produced["belt"],
           "active_command_caps_Nm": CAPS, "generated_urdf_effort_Nm": [x[0] for x in limit],
           "generated_urdf_speed_rad_s": [x[1] for x in limit],
           "oem_urdf_effort_Nm": CAPS, "oem_urdf_speed_rad_s": OEM_SPEED,
           "native_state": "Bullet getJointStates()[j][3] once per real solver step including 36 settle steps"}
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(out, separators=(",", ":")) + "\n")
    close(self)

Factory.call, Factory.close = measured, finish
sys.argv[0] = str(scripts / "run_trials.py")
runpy.run_path(sys.argv[0], run_name="__main__")

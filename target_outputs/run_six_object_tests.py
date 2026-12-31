"""Behavior checks for the six part-dependency objects.

Usage:
    python run_six_object_tests.py [folder]     (folder holds 01_...xml to 06_...xml; default: this script's folder)

Every check drives the model the way a person would in MuJoCo Studio: the Controls panel
actuators, or a Ctrl + right-drag emulated with the viewer's own calls
(mjv_initPerturb, then mjv_applyPerturbForce every step). Model state is never edited by hand.
"""
import math
import os
import sys

import mujoco
import numpy as np


class Sim:
    def __init__(self, path):
        self.m = mujoco.MjModel.from_xml_path(path)
        self.d = mujoco.MjData(self.m)
        mujoco.mj_forward(self.m, self.d)
        self.scene = mujoco.MjvScene(self.m, maxgeom=5000)
        self.camera = mujoco.MjvCamera()
        mujoco.mjv_defaultFreeCamera(self.m, self.camera)
        self.option = mujoco.MjvOption()

    def q(self, joint):
        return float(self.d.qpos[self.m.joint(joint).qposadr[0]])

    def qd(self, joint):
        return float(self.d.qvel[self.m.joint(joint).dofadr[0]])

    def set_ctrl(self, ctrl):
        self.d.ctrl[:] = 0.0
        for name, value in ctrl.items():
            self.d.ctrl[self.m.actuator(name).id] = value

    def run(self, seconds, **ctrl):
        self.set_ctrl(ctrl)
        for _ in range(int(round(seconds / self.m.opt.timestep))):
            mujoco.mj_step(self.m, self.d)

    def point(self, geom, local=(0.0, 0.0, 0.0)):
        g = self.m.geom(geom).id
        return self.d.geom_xpos[g] + self.d.geom_xmat[g].reshape(3, 3) @ np.asarray(local, dtype=float)

    def _grab(self, body, grab, mode):
        mujoco.mjv_updateScene(self.m, self.d, self.option, None, self.camera, mujoco.mjtCatBit.mjCAT_ALL, self.scene)
        pert = mujoco.MjvPerturb()
        pert.select = self.m.body(body).id
        b = pert.select
        pert.localpos = self.d.xmat[b].reshape(3, 3).T @ (np.asarray(grab, dtype=float) - self.d.xpos[b])
        mujoco.mjv_initPerturb(self.m, self.d, self.scene, pert)
        pert.active = int(mode)
        return pert

    def _step_tracked(self, pert, track, extremes):
        self.d.xfrc_applied[:] = 0.0
        if pert is not None:
            mujoco.mjv_applyPerturbForce(self.m, self.d, pert)
        mujoco.mj_step(self.m, self.d)
        if track:
            v = self.q(track)
            extremes[0], extremes[1] = max(extremes[0], v), min(extremes[1], v)

    def drag(self, body, grab, target, seconds=1.5, ramp=0.6, settle=0.5, track=None, **ctrl):
        """Ctrl + right-drag: grab `body` at world point `grab`, move the mouse target to `target`.
        Returns the (max, min) of joint `track` while the mouse is held."""
        self.set_ctrl(ctrl)
        pert = self._grab(body, grab, mujoco.mjtPertBit.mjPERT_TRANSLATE)
        start = np.array(pert.refselpos)
        target = np.asarray(target, dtype=float)
        ext = [-np.inf, np.inf]
        for i in range(int(round(seconds / self.m.opt.timestep))):
            a = min(1.0, i * self.m.opt.timestep / ramp) if ramp > 0 else 1.0
            pert.refselpos[:] = start + a * (target - start)
            self._step_tracked(pert, track, ext)
        self.d.xfrc_applied[:] = 0.0
        self.run(settle, **ctrl)
        return ext[0], ext[1]

    def snap_drag(self, body, grab, first, second, first_seconds=0.3, second_seconds=0.7, track=None):
        """Ctrl + right-drag that holds the mouse target at grab + `first`, then jumps it to grab + `second`
        in a single frame (a fast flick). Returns the (max, min) of joint `track` during the flick."""
        pert = self._grab(body, grab, mujoco.mjtPertBit.mjPERT_TRANSLATE)
        start = np.array(pert.refselpos)
        ext = [-np.inf, np.inf]
        pert.refselpos[:] = start + np.asarray(first, dtype=float)
        for _ in range(int(round(first_seconds / self.m.opt.timestep))):
            self._step_tracked(pert, None, ext)
        pert.refselpos[:] = start + np.asarray(second, dtype=float)
        for _ in range(int(round(second_seconds / self.m.opt.timestep))):
            self._step_tracked(pert, track, ext)
        self.d.xfrc_applied[:] = 0.0
        return ext[0], ext[1]

    def rotate_drag(self, body, axis, degrees, seconds=1.0, track=None):
        """Ctrl + left-drag: ask the viewer to rotate `body` by `degrees` about the world `axis`."""
        b = self.m.body(body).id
        pert = self._grab(body, self.d.xpos[b], mujoco.mjtPertBit.mjPERT_ROTATE)
        turn, target = np.zeros(4), np.zeros(4)
        mujoco.mju_axisAngle2Quat(turn, np.asarray(axis, dtype=float), math.radians(degrees))
        mujoco.mju_mulQuat(target, turn, self.d.xquat[b].copy())
        pert.refquat[:] = target
        ext = [-np.inf, np.inf]
        for _ in range(int(round(seconds / self.m.opt.timestep))):
            self._step_tracked(pert, track, ext)
        self.d.xfrc_applied[:] = 0.0
        return ext[0], ext[1]

    def force(self, body, geom, force, seconds, track=None):
        """Apply a constant external force (N, world frame) at the centre of `geom`, starting instantly."""
        b = self.m.body(body).id
        ext = [-np.inf, np.inf]
        for _ in range(int(round(seconds / self.m.opt.timestep))):
            self.d.qfrc_applied[:] = 0.0
            mujoco.mj_applyFT(self.m, self.d, np.asarray(force, dtype=float), np.zeros(3), self.point(geom), b,
                              self.d.qfrc_applied)
            self._step_tracked(None, track, ext)
        self.d.qfrc_applied[:] = 0.0
        return ext[0], ext[1]


RESULTS = []


def check(obj, test, passed, measured):
    RESULTS.append((obj, test, bool(passed), measured))


def deg(x):
    return math.degrees(x)


def test_bottle(path):
    o = "01 bottle"
    s = Sim(path)
    s.run(0.2)
    for dist, label in ((0.03, "3 cm"), (0.5, "50 cm"), (10.0, "10 m")):
        tab = s.point("lid_tab")
        top, _ = s.drag("lid", tab, tab + [0, 0, dist], track="lid_hinge")
        check(o, f"LOCKED: drag the lid {label} up -> stays shut", top < math.radians(0.5), f"lid at most {deg(top):.2f} deg")
    top, _ = s.rotate_drag("lid", (-1, 0, 0), 180, track="lid_hinge")
    check(o, "LOCKED: rotate-drag the lid 180 deg -> stays shut", top < math.radians(0.5), f"lid at most {deg(top):.2f} deg")
    top, _ = s.force("lid", "lid_tab", (0, 0, 1e6), 0.3, track="lid_hinge")
    check(o, "LOCKED: 1,000,000 N up on the lid, applied instantly -> stays shut", top < math.radians(0.5),
          f"lid at most {deg(top):.2f} deg")
    s.run(0.2)
    s.force("lid", "lid_tab", (0, 0, -50), 0.2)
    top, _ = s.force("lid", "lid_tab", (0, 0, 5000), 0.3, track="lid_hinge")
    check(o, "LOCKED: lid pushed down hard, then yanked up with 5,000 N at once -> stays shut",
          top < math.radians(2), f"lid at most {deg(top):.2f} deg")
    s.run(0.2)
    tab = s.point("lid_tab")
    top, _ = s.snap_drag("lid", tab, (0, 0, -0.05), (0, 0, 50.0), track="lid_hinge")
    check(o, "LOCKED: lid pushed down, then the mouse flicked 50 m up -> stays shut",
          top < math.radians(2), f"lid at most {deg(top):.2f} deg")
    s.run(0.3)
    s.run(0.3, press_button=4)
    s.run(1.5)
    check(o, "PRESS once (4 N), let go -> lid flips open", s.q("lid_hinge") > 2.3, f"lid {deg(s.q('lid_hinge')):.0f} deg")
    check(o, "RELEASED: button and bolt spring back, lid stays open",
          s.q("rocker_pivot") < math.radians(1) and s.q("bolt_slide") > -0.0002 and s.q("lid_hinge") > 2.3,
          f"button {deg(s.q('rocker_pivot')):.1f} deg, bolt {s.q('bolt_slide')*1000:.2f} mm, lid {deg(s.q('lid_hinge')):.0f} deg")
    s.run(1.5, push_lid=0.25)
    s.run(1.0)
    check(o, "RESET: push the lid shut -> bolt slides back over the tab, lid stays shut",
          s.q("lid_hinge") < math.radians(0.5) and s.q("bolt_slide") > -0.0002,
          f"lid {deg(s.q('lid_hinge')):.2f} deg, bolt {s.q('bolt_slide')*1000:.2f} mm")
    top, _ = s.force("lid", "lid_tab", (0, 0, 1e5), 0.3, track="lid_hinge")
    check(o, "Locked again: 100,000 N up on the lid -> stays shut", top < math.radians(0.5), f"lid at most {deg(top):.2f} deg")

    s = Sim(path)
    s.run(0.2)
    pad = s.point("button_pad")
    s.drag("rocker", pad, pad + [0, 0.02, 0], seconds=0.6, settle=1.5)
    check(o, "Mouse: drag the button in -> lid flips open", s.q("lid_hinge") > 2.0, f"lid {deg(s.q('lid_hinge')):.0f} deg")
    tab = s.point("lid_tab")
    s.drag("lid", tab, [0, -0.12, 0.30], seconds=1.0, settle=0.0)
    tab = s.point("lid_tab")
    s.drag("lid", tab, [0, -0.045, 0.15], seconds=1.0, settle=1.0)
    check(o, "Mouse: drag the lid over and down onto the bottle -> latched shut", s.q("lid_hinge") < math.radians(0.5),
          f"lid {deg(s.q('lid_hinge')):.2f} deg")
    tab = s.point("lid_tab")
    top, _ = s.drag("lid", tab, tab + [0, 0, 10.0], track="lid_hinge")
    check(o, "Mouse: then drag the lid 10 m up -> stays shut", top < math.radians(0.5), f"lid at most {deg(top):.2f} deg")


SCREEN_RIGHT = np.array([0.883, 0.469, 0.0])   # screen-right in the suitcase's default view (a drag in the view plane)


def test_suitcase(path):
    o = "02 suitcase"

    def press(s):
        cap = s.point("button_cap")
        s.drag("button", cap, cap + 0.04 * SCREEN_RIGHT, seconds=1.0, settle=0.3)

    def pull_out(s):
        cap = s.point("button_cap")
        s.drag("button", cap, cap - 0.06 * SCREEN_RIGHT, seconds=1.0, settle=0.3)

    def to_17(s):
        s.run(0.4, push_button=10)
        grip = s.point("grip")
        s.drag("handle", grip, grip + [0, 0, 0.09], seconds=1.0, settle=0.2)
        s.run(0.4, push_button=-10)
        s.run(1.0, lift_handle=30)
        s.run(0.3)

    s = Sim(path)
    s.run(0.3)
    for dist, label in ((0.2, "20 cm"), (10.0, "10 m")):
        grip = s.point("grip")
        top, _ = s.drag("handle", grip, grip + [0, 0, dist], track="handle_slide")
        check(o, f"LOCKED: drag the grip {label} up -> handle stays down", top < 0.005, f"handle at most {top*100:.2f} cm")
    top, _ = s.snap_drag("handle", s.point("grip"), (0, 0, 0), (0, 0, 50.0), track="handle_slide")
    check(o, "LOCKED: flick the grip 50 m up in one frame -> handle stays down", top < 0.01 and s.q("pin_slide") > -0.001,
          f"handle at most {top*100:.2f} cm, pin {s.q('pin_slide')*1000:.1f} mm")
    s.run(0.5)
    cap = s.point("button_cap")
    s.drag("button", cap, cap + 0.04 * SCREEN_RIGHT, seconds=1.0, settle=3.0)
    check(o, "PRESS: drag the button in (screen-right) and let go -> it stays pressed (3 s later)",
          s.q("button_press") > 0.0095 and s.q("pin_slide") < -0.009,
          f"button {s.q('button_press')*1000:.1f} mm in, pin pulled {-s.q('pin_slide')*1000:.1f} mm")
    grip = s.point("grip")
    s.drag("handle", grip, grip + [0, 0, 0.25], seconds=1.5, settle=0.0)
    left = s.q("handle_slide")
    s.run(2.0)
    check(o, "HOLD: with the button in, drag the grip up -> handle slides and stays where left",
          0.2 < left < 0.3 and abs(s.q("handle_slide") - left) < 0.002 and s.q("button_press") > 0.0095,
          f"handle {left*100:.1f} cm, 2 s later {s.q('handle_slide')*100:.1f} cm")
    pull_out(s)
    check(o, "RELEASE: drag the button out (screen-left) -> it comes back out", s.q("button_press") < 0.001,
          f"button {s.q('button_press')*1000:.1f} mm in")
    grip = s.point("grip")
    s.drag("handle", grip, grip + [0, 0, -0.30], seconds=1.5, settle=0.5)
    check(o, "  then drag the grip down -> the pin catches the 17 cm notch", 0.165 < s.q("handle_slide") < 0.175,
          f"handle {s.q('handle_slide')*100:.1f} cm")
    grip = s.point("grip")
    top, _ = s.drag("handle", grip, grip + [0, 0, 10.0], track="handle_slide")
    grip = s.point("grip")
    _, low = s.drag("handle", grip, grip + [0, 0, -10.0], track="handle_slide")
    check(o, "Caught at 17 cm: drag the grip 10 m up, then 10 m down -> it stays", top < 0.176 and low > 0.162,
          f"handle between {low*100:.1f} and {top*100:.1f} cm")

    s = Sim(path)
    s.run(0.3)
    to_17(s)
    h0 = s.q("handle_slide")
    hi, _ = s.snap_drag("handle", s.point("grip"), (0, 0, 0), (0, 0, 50.0), track="handle_slide")
    _, lo = s.snap_drag("handle", s.point("grip"), (0, 0, 0), (0, 0, -50.0), track="handle_slide")
    check(o, "Locked at 17 cm: flick the grip 50 m up, then 50 m down -> it stays",
          0.165 < h0 < 0.176 and hi < 0.18 and lo > 0.16, f"rested at {h0*100:.1f} cm, moved between {lo*100:.1f} and {hi*100:.1f} cm")

    s = Sim(path)
    s.run(0.3)
    press(s)
    grip = s.point("grip")
    s.drag("handle", grip, grip + [0, 0, 0.08], seconds=1.0, settle=0.3)
    start = s.q("handle_slide")
    pull_out(s)
    grip = s.point("grip")
    s.drag("handle", grip, grip + [0, 0, 0.3], seconds=1.5, settle=0.5)
    check(o, "Pull the button out at 8 cm, keep pulling up -> pin catches the next notch up (17 cm)",
          0.04 < start < 0.12 and 0.165 < s.q("handle_slide") < 0.176,
          f"button pulled out at {start*100:.1f} cm, handle stopped at {s.q('handle_slide')*100:.1f} cm")
    press(s)
    grip = s.point("grip")
    s.drag("handle", grip, grip + [0, 0, -0.3], seconds=1.5, settle=0.3)
    pull_out(s)
    grip = s.point("grip")
    top, _ = s.drag("handle", grip, grip + [0, 0, 10.0], track="handle_slide")
    check(o, "RESET: press, push the handle down, pull the button out -> locked at the bottom",
          top < 0.005 and s.q("button_press") < 0.001, f"handle at most {top*100:.2f} cm under a 10 m drag")

    s = Sim(path)
    s.run(0.3)
    s.run(0.4, push_button=10)
    s.run(2.0)
    pressed = s.q("button_press")
    s.run(1.5, lift_handle=30)
    s.run(1.0)
    up = s.q("handle_slide")
    s.run(0.5, push_button=-10)
    s.run(0.3)
    out = s.q("button_press")
    s.run(1.5, lift_handle=-20)
    check(o, "Controls: push_button +10 then 0 -> stays in; lift_handle 30 -> 34 cm; push_button -10 -> locked",
          pressed > 0.0095 and up > 0.335 and out < 0.001 and s.q("handle_slide") > 0.33,
          f"button {pressed*1000:.1f} mm, handle {up*100:.1f} cm, button out {out*1000:.1f} mm, "
          f"then pushed down: {s.q('handle_slide')*100:.1f} cm")


def test_cabinet(path):
    o = "03 cabinet"
    s = Sim(path)
    handle = s.point("handle_bar")
    s.drag("door", handle, handle + [0, -0.10, 0])
    check(o, "LOCKED: drag the door handle out 10 cm -> door stays shut", s.q("door_hinge") < 0.02,
          f"door {deg(s.q('door_hinge')):.1f} deg")
    tip = s.point("cam_bar", (0.03, 0, 0))
    s.drag("cam", tip, tip + [-0.06, 0, 0.065])
    check(o, "TURN: drag the cam end up -> quarter turn", s.q("cam_turn") > 1.5, f"cam {deg(s.q('cam_turn')):.0f} deg")
    handle = s.point("handle_bar")
    s.drag("door", handle, handle + [0, -0.25, 0])
    check(o, "OPEN: drag the door handle out -> door opens", s.q("door_hinge") > 0.5, f"door {deg(s.q('door_hinge')):.0f} deg")
    s.run(1.0, turn_cam=-0.2)
    s.run(1.5, swing_door=-2)
    check(o, "Cam turned back while open -> door cannot close (deadbolt)", s.q("door_hinge") > 0.02,
          f"door {deg(s.q('door_hinge')):.1f} deg")
    s.run(1.0, turn_cam=0.2)
    s.run(2.0, swing_door=-2)
    s.run(1.0, turn_cam=-0.2)
    check(o, "RESET: close the door, turn the cam back", s.q("door_hinge") < 0.01 and s.q("cam_turn") < 0.05,
          f"door {deg(s.q('door_hinge')):.1f} deg, cam {deg(s.q('cam_turn')):.0f} deg")
    s.run(1.5, swing_door=3)
    check(o, "Locked again: 3 N*m on the door -> stays shut", s.q("door_hinge") < 0.02, f"door {deg(s.q('door_hinge')):.1f} deg")


def test_oven(path):
    o = "04 oven"
    s = Sim(path)
    check(o, "Starts PARTLY OPEN (20 deg)", abs(s.q("door_hinge") - 0.35) < 0.01, f"door {deg(s.q('door_hinge')):.0f} deg")
    s.run(1.5, pull_rack=10)
    check(o, "PULL + CONTACT: rack stops against the half-open door",
          0.03 < s.q("rack_slide") < 0.09 and abs(s.q("door_hinge") - 0.35) < 0.03,
          f"rack {s.q('rack_slide')*100:.1f} cm, door {deg(s.q('door_hinge')):.0f} deg")
    s.run(0.5)
    front = s.point("rack_front")
    s.drag("rack", front, front + [0, -0.10, 0])
    check(o, "Mouse: drag the rack 10 cm -> still stopped by the door",
          s.q("rack_slide") < 0.09 and abs(s.q("door_hinge") - 0.35) < 0.05,
          f"rack {s.q('rack_slide')*100:.1f} cm, door {deg(s.q('door_hinge')):.0f} deg")
    s.run(0.5, pull_rack=-10)
    s.run(1.5, door_torque=12)
    s.run(1.0)
    check(o, "LOWER DOOR: door goes down and stays there", s.q("door_hinge") > 1.5, f"door {deg(s.q('door_hinge')):.0f} deg")
    s.run(1.5, pull_rack=10)
    check(o, "PULL AGAIN: rack comes all the way out", s.q("rack_slide") > 0.23, f"rack {s.q('rack_slide')*100:.1f} cm")
    s.run(1.5, pull_rack=-10)
    s.run(2.0, door_torque=-12)
    check(o, "RESET: rack back in, door raised shut", s.q("rack_slide") < 0.005 and s.q("door_hinge") < 0.02,
          f"rack {s.q('rack_slide')*100:.1f} cm, door {deg(s.q('door_hinge')):.1f} deg")
    s.run(1.5, pull_rack=10)
    check(o, "Door shut: rack only reaches the door", s.q("rack_slide") < 0.035, f"rack {s.q('rack_slide')*100:.1f} cm")
    s = Sim(path)
    handle = s.point("handle_bar")
    s.drag("door", handle, handle + [0, -0.15, -0.20], seconds=1.5)
    check(o, "Mouse: drag the door handle down -> door lowers", s.q("door_hinge") > 1.2, f"door {deg(s.q('door_hinge')):.0f} deg")


def test_pedal_bin(path):
    o = "05 pedal bin"
    s = Sim(path)
    s.run(0.5)
    check(o, "REST: pedal up, lid closed", s.q("lid_hinge") < 0.01 and s.q("pedal_hinge") < 0.01,
          f"lid {deg(s.q('lid_hinge')):.1f} deg, pedal {deg(s.q('pedal_hinge')):.1f} deg")
    s.run(1.5, press_pedal=20)
    check(o, "PRESS: pedal down -> rod lifts the lid", s.q("lid_hinge") > 1.0, f"lid {deg(s.q('lid_hinge')):.0f} deg")
    s.run(2.0, press_pedal=20)
    check(o, "HOLD: lid stays raised while the pedal is held", s.q("lid_hinge") > 1.0, f"lid {deg(s.q('lid_hinge')):.0f} deg")
    s.run(2.0)
    check(o, "RELEASE: lid swings shut, pedal comes back up", s.q("lid_hinge") < 0.03 and s.q("pedal_hinge") < 0.02,
          f"lid {deg(s.q('lid_hinge')):.1f} deg, pedal {deg(s.q('pedal_hinge')):.1f} deg")
    pad = s.point("pedal_pad")
    s.drag("pedal", pad, pad + [0, 0, -0.03], seconds=1.5, settle=0.0)
    check(o, "Mouse: drag the pedal down -> lid opens", s.q("lid_hinge") > 0.8, f"lid {deg(s.q('lid_hinge')):.0f} deg")


def test_door(path):
    o = "06 door"
    s = Sim(path)
    expected = {0.84: (22.4, 46.3), 1.0: (30.3, 51.2), 2.0: (61.2, 16.9), 3.0: (71.4, 5.6), 4.0: (74.7, 1.8), 5.0: (75.9, 0.6)}
    got = {}
    dt = s.m.opt.timestep
    for i in range(1, int(round(5.0 / dt)) + 1):
        s.set_ctrl({"push_force": 10.0 if i <= int(round(1.0 / dt)) else 0.0})
        mujoco.mj_step(s.m, s.d)
        t = round(i * dt, 6)
        if t in expected:
            got[t] = (deg(s.q("hinge")), deg(s.qd("hinge")))
    for t, (a, w) in expected.items():
        ga, gw = got[t]
        check(o, f"t = {t:.2f} s: slide says {a} deg, {w} deg/s", abs(ga - a) < 0.3 and abs(gw - w) < 0.5,
              f"sim {ga:.1f} deg, {gw:.1f} deg/s")


TESTS = [("01_flip_top_bottle.xml", test_bottle), ("02_suitcase_handle.xml", test_suitcase),
         ("03_cabinet_door.xml", test_cabinet), ("04_oven_rack.xml", test_oven),
         ("05_pedal_bin.xml", test_pedal_bin), ("06_door_push.xml", test_door)]

if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    only = sys.argv[2:]
    for name, fn in TESTS:
        if only and not any(k in name for k in only):
            continue
        fn(os.path.join(folder, name))
    width = max(len(t) for _, t, _, _ in RESULTS)
    for obj, test, passed, measured in RESULTS:
        print(f"{'PASS' if passed else 'FAIL'}  {obj:<12} {test:<{width}}  {measured}")
    print(f"\n{sum(p for _, _, p, _ in RESULTS)}/{len(RESULTS)} checks passed")

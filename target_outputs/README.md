# Six part-dependent articulated objects (MuJoCo MJCF)

These are the six example objects from the "Expected Outcome Example" and "Visualization Demo" slides, built as MuJoCo assets you can run.

Every dependency comes only from geometry and contact. There are no scripts, no equality constraints, and no joint limits that code changes at run time. This is the L3 level in the realization ladder (independent joints → scripted → constraint → mechanism).

| File | Slide category | Mechanism |
|---|---|---|
| `01_flip_top_bottle.xml` | 1. Part lock controlled by a one-time button | A bolt inside the latch housing sits over a tab on the lid. The bolt only slides sideways, so pulling the lid cannot move it. Pressing the button pulls the bolt off the tab, and the hinge spring flips the lid open. |
| `02_suitcase_handle.xml` | 2. Part lock controlled by a constant-time button | A spring-loaded pin sits in a notched rack. While the button on the front of the grip is pressed in, a flat wedge holds the pin out. The button stays in until you pull it back out. |
| `03_cabinet_door.xml` | 3. Part lock controlled by a knob switch | An orange cam sits behind the lip of a keeper. A quarter turn lifts it clear. |
| `04_oven_rack.xml` | 4. Motion eligibility that depends on another part | When the door is half open, the rack's front edge hits the door. Once the door is lowered, the rack slides all the way out. |
| `05_pedal_bin.xml` | 5. Conditional motion on other parts | The pedal lever pushes a rod, and the rod pushes the lid up. Everything is contact, and gravity brings it all back. |
| `06_door_push.xml` | 6. Motion plausibility under an external force | A 20 kg door with hinge damping of 6 N·m·s/rad, pushed with 10 N for 1 s. |

Other files:

- `run_six_object_tests.py` runs all the behavior checks: `python run_six_object_tests.py` (needs `pip install mujoco`). Current result: **51/51 PASS**.
- `six_objects_storyboard.png` shows four states of each object. Every frame is rendered from the simulation, not posed.

## Operating them in MuJoCo Studio

You can drag any XML straight into MuJoCo Studio. When it opens, the view faces the front of the object. The bottle and the suitcase use a 0.1 ms timestep so their locks stay rigid under extreme forces. Both still run many times faster than real time.

- **Mouse**: double-click a part to select it, then **Ctrl + right-drag** to apply a force. Every file raises the force scale (`<map stiffness>`), so a drag is strong enough to move the part.
- **Controls panel**: every actuator is a plain force or torque motor and defaults to 0. Nothing holds a part in place. When you are done, set the value back to 0.
- **Joints panel**: this sets joint positions directly. It skips the physics, so it can push a part through a lock. To check a dependency, use the mouse or the Controls panel.

### 1. Flip-top bottle (press-to-release latch)

- LOCKED: the lid cannot be opened by pulling on it, however hard. The lid's tab pushes straight up into the bolt, and the bolt can only slide sideways, so that push cannot move it. Try a long mouse drag, a rotate-drag (Ctrl + left-drag), or a sudden flick.
- PRESS: drag the orange button into the bottle (in the default view, drag it to the right), or set `press_button` to 4 briefly and then back to 0. The lid flips open by itself.
- RELEASED: the bolt slides back and pushes the button back out. The lid stays open.
- RESET: drag the lid over the top and then down onto the bottle, or set `push_lid` to 0.25. The tab rides down the bolt's slope, pushes the bolt aside, and the bolt snaps back over it.

The bolt and the button lever are hidden inside the dark latch housing. The storyboard shows them with the housing removed.

### 2. Suitcase handle (hold-to-release lock)

The orange button is on the front of the grip. It has no return spring, so once you press it in, it stays in. That lets you work it with one mouse.

- LOCKED: drag the grip up or down, as hard as you like, and the handle does not move.
- HOLD: press the button in by dragging it toward the back of the grip (in the default view, drag it to the right), or set `push_button` to 10 and then back to 0. The pin comes out of its notch. Now drag the grip up or down. The handle stays wherever you leave it, because friction is larger than its weight. You can also use `lift_handle` (30 to lift, -20 to lower).
- RELEASE: pull the button back out (drag it toward you, to the left in the default view), or set `push_button` to -10. If the handle is between notches, keep moving it and the pin drops into the next notch and stops it. The notches are at 0, 17 and 34 cm.
- RESET: press the button, push the handle down, then pull the button out. The handle is locked at the bottom again.

The button and everything it drives move only sideways: the button and the wedge move front to back, and the pin moves left to right. So pulling, pushing or jerking the handle up and down cannot move any of them. Only the button unlocks the handle.

### 3. Cabinet door (quarter-turn rotary lock)

- LOCKED: drag the steel handle toward you and the door does not move.
- TURN: grab the outer end of the orange cam and drag it up a quarter turn. You can also set `turn_cam` to 0.2.
- OPEN: drag the handle toward you, or set `swing_door` to 2.
- RESET: close the door first, then turn the cam back with `turn_cam` set to -0.2. If you turn the cam back while the door is open, the door cannot close, just like a deadbolt.

### 4. Oven rack (contact-limited travel)

- PARTLY OPEN: the door starts at 20°.
- PULL / CONTACT: drag the rack toward you, or set `pull_rack` to 10. It stops against the door after about 6 cm.
- LOWER DOOR: drag the door handle down, or set `door_torque` to 12. The hinge friction is 8 N·m, so a smaller torque cannot move the door.
- PULL AGAIN: the same pull now takes the rack all the way out, to 24 cm.
- RESET: push the rack in with `pull_rack` at -10, then raise the door with `door_torque` at -12.

### 5. Pedal bin (mechanically coupled motion)

- PRESS / HOLD: drag the orange pedal down, or set `press_pedal` to 20. The lid opens to about 66° and stays open while you hold.
- RELEASE: let go, or set `press_pedal` to 0. Gravity closes the lid, and the rod and pedal return with it.

### 6. Door pushed by 10 N

Set `push_force` to 10, then set it back to 0 after 1 s. You can also drag the door with the mouse.

| t (s) | Slide | Simulation |
|---|---|---|
| 0.84 | 22.4°, 46.3°/s | 22.5°, 46.3°/s |
| 1 | 30.3°, 51.2°/s | 30.3°, 51.2°/s |
| 2 | 61.2°, 16.9°/s | 61.2°, 16.9°/s |
| 3 | 71.4°, 5.6°/s | 71.4°, 5.6°/s |
| 4 | 74.7°, 1.8°/s | 74.7°, 1.8°/s |
| 5 | 75.9°, 0.6°/s | 75.9°, 0.6°/s |

## About springs

Only the bottle and the suitcase use springs, and only because the behavior on the slides needs them:

- **Bottle**: a hinge spring flips the lid open after one press. A bolt spring slides the bolt back over the tab, and that also pushes the button back out.
- **Suitcase**: only the pin has a spring, which makes it drop into the next notch. The button has no spring and stays where you put it.

If you drag one of these spring-loaded joints in the Joints panel, it springs back. That is expected. The other four objects have no springs. Their parts stay where you leave them, through gravity compensation and joint friction, or they return by gravity.

## What the tests check

Each check drives the object the way a person would in Studio. It moves a Controls actuator, or it emulates a mouse drag with the viewer's own calls (`mjv_initPerturb` followed by `mjv_applyPerturbForce` at every step). That covers Ctrl + right-drag, Ctrl + left-drag, and a flick where the mouse target jumps far in a single frame. The test never writes a joint value directly.

- **Bottle, locked**: the lid moves at most 0.06° under every mouse test: drags of 3 cm, 50 cm and 10 m (about 1,900 N), and a 180° rotate-drag. It moves at most 0.09° under 1,000,000 N applied at once. The worst case is pushing the lid down hard and then yanking it up at once, either with 5,000 N or with a 50 m mouse flick (about 4,000 N). The lid moves at most 1.2° and stays shut.
- **Suitcase, locked**: with the handle at the bottom notch, drags of 20 cm and 10 m and a 50 m flick move it at most 5 mm. At the 17 cm notch, 50 m flicks up and down keep it within the notch (16.6 to 17.5 cm). The button never moves.
- **Releases**: the bottle lid opens to 143°. The suitcase button stays fully in (10 mm) 3 s after a mouse press, and the handle stays where it is left (24.9 cm). The cabinet cam turns 88°. The pedal bin lid opens to 66°.
- **Notch catching**: pulling the suitcase button out at 24.9 cm and dragging the grip down catches the handle at 16.7 cm. Pulling it out at 7.6 cm while still pulling the grip up stops the handle at 17.3 cm.
- **Contact limit**: the oven rack stops at 6.3 cm, both with a 10 N pull and with a mouse drag. After the door is lowered, the rack reaches 24 cm.
- **Door**: all six time points match the slide (table above).

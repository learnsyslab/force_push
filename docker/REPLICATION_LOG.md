---
venue: RAL
year: 2024
repo: utiasDSL__force_push
url: https://github.com/utiasDSL/force_push
commit: e330c8a
paper: "Force Push: Robust Single-Point Pushing With Force Feedback"
languages: Python
ros: ROS 1 Noetic
upstream_docker: none
replication_files: Dockerfile, docker/run_demo.sh, docker/run_sim.py, docker/evaluate.py, docker/common.py, docker/paper_fig6_fig7.npz, docker/paper_fig8_fig9.csv
base_image: ros:noetic-ros-core-focal
gpu_required: "no"
data: "none needed: the scenarios are constants of the authors' script; paper curves read from the vector graphics of Fig. 6 to 9 (arXiv 2401.17517v2)"
demo: "the simulations of Sec. VI (box and cylinder; straight path, curved path, curved path with walls) with the authors' pyb_simulation_many.py and patched PyBullet, headless, compared curve by curve with Fig. 6 to 9; 96 scenarios by default, all 1458 with FULL=1"
run_command: docker build -t osrr/utiasdsl__force_push:demo . && docker run --rm --cpus=3 --memory=24g -e NVIDIA_VISIBLE_DEVICES=void osrr/utiasdsl__force_push:demo
result: success
result_detail: "all 1458 simulations of Fig. 6 and 7 (2 sliders x 3 environments x 243 scenarios, 300 s each) run without failure and converge, as in the paper; maximum deviation in the six cases within 0.002 m of the paper's stars (1.17 to 2.63 m); median distance to the paper's own curves 0.0016 to 0.0091 m, largest 0.115 m; poses of Fig. 8 and 9 within 0.001 m, edge switch of Fig. 9 reproduced; 29/29 checks. Real-robot results (Fig. 11 to 14) not checked"
fixes: "patched PyBullet built from source (adamheins/bullet3 36ab535); packages.ros.org instead of snapshots.ros.org (403); mobile_manipulation_central pinned to f33ff06 (last commit before the tag ral-revisions); Python 3.8 versions of matplotlib and scipy, below requirements.txt; Pinocchio Python path; headless OpenCV; wrapper without IPython shell on failure, ends without unloading PyBullet (abort at exit)"
image_size: 3.54 GB
build_minutes: 4
work_minutes: 205
date: "2026-12-30"
---

## Summary

The simulation study of the paper (Sec. VI) is reproduced with the authors' code. All 1458 simulations of Fig. 6 and 7
were run: Box and Cylinder, on a straight path, on a curved path, and on the curved path with walls, 243 scenarios each.
None fails, and all end near the path, as the paper says. The figures are vector graphics that contain every single
trajectory, so each of our runs could be compared with the paper's curve of the same scenario: the median distance is
between 1.6 and 9.1 mm for paths of up to 30 m. The two sample runs of Fig. 8 and the change of the contact edge in
Fig. 9 also come out as drawn.

The pass criterion was written before the first simulation and was not changed: 29 of 29 checks.
The experiments on the real robot (Fig. 11 to 14) cannot be checked.

## Repository

- Python package `force_push` (controllers, paths, PyBullet bodies, analysis) and scripts. The simulation of the paper is
  `scripts/simulation/pyb_simulation_many.py`; its constants are those of Tables I and II.
- **Commit tested: e330c8a** (`main`). The tag `ral-revisions` (d132bdd, 30 April 2024) belongs to the published paper;
  `git diff ral-revisions main` shows changes in the README only. Older tags: `initial-ral-submission`, `icra23`.
- Other sources:

| repository | commit | why |
|---|---|---|
| adamheins/bullet3 | 36ab535 (15 Nov 2023) | the authors' patch of PyBullet, two commits on top of bulletphysics/bullet3 39b8de7; head of pull request 4539, still open |
| utiasDSL/mobile_manipulation_central | f33ff06 (21 Apr 2024) | last commit before the tag |

- Is ROS needed? No node runs in the simulation, but `force_push/__init__.py` and `mobile_manipulation_central/__init__.py`
  import `rospy`, `rospkg`, message packages, Pinocchio and a compiled module. To keep the authors' files unchanged the
  image has a small Noetic (`ros-core`) and builds both packages with `catkin_make`.

## Steps

1. Read the paper from the text and from the images of pages 4 to 6. Fig. 6 and 7 hold 6 x 243 curves in the PDF, Fig. 8
   and 9 the slider poses. They were read from the paths, with the grid lines as scale. The curves are in the loop order
   of the script: the initial lateral offset (-0.4, 0, 0.4 m) of all 1458 curves fits.
2. **Pass criterion, written before the first simulation** (15:08; first simulation 15:22):
   - C1: the authors' success flag is true in all 243 scenarios of every case, with the full 300 s after contact.
   - C2: the largest final distance from the path is at most that of the paper's curves + 0.05 m.
   - C3: the maximum deviation (authors' `compute_simulation_extreme_points`) is within 0.10 m of the paper's star,
     0.25 m with walls.
   - C4: mean distance of each trajectory to the paper's curve: without walls median <= 0.03 m and 95 % <= 0.10 m, with
     walls median <= 0.10 m.
   - C5 (Fig. 8): contact point ends within 5 cm of the edge centre with mu_c = 0, moves less than 5 cm with mu_c = 1;
     drawn poses within 0.10 m. C6 (Fig. 9): the pusher ends on another edge.

   The limits, the distance of C4 and the pose comparison are our own; the reference is the paper's own data.
3. Build problems.
   - `requirements.txt` asks for `matplotlib>=3.8.2` and `scipy>=1.11.4`, which need Python 3.9; the README names Python
     3.8. Used: 3.7.5 and 1.10.1. `jax`, `jaxlie` and `pymanopt` are left out (only a hardware calibration script).
   - `mobile_manipulation_central`: `tf/transform_datatypes.h: No such file` (package `ros-noetic-tf` added).
   - `ImportError: libBulletRoboticsGUI.so.3.25`: the CMake build of PyBullet uses shared libraries, all are copied.
   - `ModuleNotFoundError: No module named 'pinocchio'`: path of the ROS package added.
4. `docker/run_sim.py` loads the unchanged script and starts its `main()` with `--no-gui`. It writes one file per scenario,
   replaces the IPython shell that opens after a failed scenario, and counts the controller messages.
5. Complete grid: 7374 s with three processes on 3 cores: PASS.
6. Python aborted at the end of each process of that run (`malloc_consolidate(): invalid chunk size`), after all results
   were saved. The same can happen when the script is only started with `--help`, and does not happen with the
   PyBullet of pip. The cause was found later, see "Test of this branch". The wrapper now ends the process without this
   step. A build with `BUILD_SHARED_LIBS=OFF` was tried and gave shared libraries again.
7. Default demo (96 scenarios) with the image of the complete run: PASS, all 96 trajectories bit-identical to the
   complete run. Repeated with the final image: PASS after 477 s, evaluation identical to the first one line by line, no abort.
8. The authors' unit tests: 23 passed.

## Result

Complete grid, 243 scenarios per case:

| case | no failure, ours / paper | max. deviation, ours / paper [m] | largest final distance from path, ours / paper [m] | distance to paper curve, median / max [m] |
|---|---|---|---|---|
| Cylinder, straight (Fig. 6) | 243 / 243 | 1.171 / 1.169 | 0.0167 / 0.0163 | 0.0054 / 0.020 |
| Box, straight (Fig. 6) | 243 / 243 | 1.678 / 1.678 | 0.0627 / 0.0625 | 0.0016 / 0.003 |
| Cylinder, curve (Fig. 7) | 243 / 243 | 2.066 / 2.068 | 0.0185 / 0.0176 | 0.0091 / 0.028 |
| Box, curve (Fig. 7) | 243 / 243 | 2.633 / 2.634 | 0.1606 / 0.1606 | 0.0046 / 0.008 |
| Cylinder, curve with walls (Fig. 7) | 243 / 243 | 1.539 / 1.540 | 0.0153 / 0.0183 | 0.0085 / 0.115 |
| Box, curve with walls (Fig. 7) | 243 / 243 | 1.840 / 1.839 | 0.0450 / 0.0450 | 0.0049 / 0.008 |

"Paper" for the maximum deviation is the star of the figure, for the final distance the end of the curves. The paper
gives no numbers in the text for these. For the Cylinder on the straight path our largest deviation is on the other side
(y = +1.17 instead of -1.17 m): the scenarios are symmetric and the two values nearly equal.

```
fig8_mu0 (box_straight, scenario 81):
  ok   C5 contact edge -x to -x, position along it -0.421 to 0.000 m (paper: slides to the centre)
  ok   C5 17 poses of the figure: largest distance 0.000 m, yaw difference 0.0 deg
fig8_mu1 (box_straight, scenario 135):
  ok   C5 contact edge -x to -x, position along it -0.421 to -0.404 m (paper: does not slide)
  ok   C5 16 poses of the figure: largest distance 0.001 m, yaw difference 0.0 deg
fig9 (box_corridor, scenario 81):
  ok   C6 contact edges: -x from 4.5 s, -y from 69.9 s (paper: switches edges after the wall)
       24 poses of the figure: largest distance 0.001 m, yaw difference 0.0 deg
[demo] 29 of 29 checks ok
[demo] RESULT: PASS
```

With walls, the admittance controller acts in 156 of the 243 Box runs and in none of the Cylinder runs (filtered force
up to 88 N and 38 N, threshold 50 N); the pusher changes the edge of the Box in 97 runs.

One scenario (300 s simulated) takes 7.8 to 20.4 s on one core of an i7-11700KF with three at the same time; host load
4.7 at the start of the grid (another job was running), 2.6 to 5.7 during it, 1.4 at the end. The authors' search for the
maximum deviation adds about 2 minutes per straight and 14 to 20 minutes per curved case.

### Extra, not judged (16 scenarios per case: uniform inertia, extreme values of the other parameters)

| setting | runs without failure | distance to the curves of Fig. 6 and 7, median per case [m] | largest [m] |
|---|---|---|---|
| as in the paper | 96 of 96 | 0.0017 to 0.0070 | 0.022 |
| mu_o = 0.5 (footnote 2) | 96 of 96 | 0.0089 to 0.0285 | 0.183 |
| stiffness 1e5, damping 1e3 (footnote 2) | 96 of 96 | 0.0026 to 0.0168 | 0.355 |
| **stock PyBullet 3.2.6** instead of the patched one | 96 of 96 | 0.068 to 0.284 | 0.904 |

- Footnote 2 ("the results are similar") holds for these scenarios. `RESULT: FAIL` in these logs only means that the curves are not those of Fig. 6 and 7.
- With the PyBullet of pip the controller also succeeds, but the curves of the paper are not reproduced (16 of 29
  checks). The version differs too, so the difference is not proved to come from the patch alone.

## How to reproduce

```
# the tested setup of this log: a fork with the same Dockerfile and all 1458 curves of the paper
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/utiasDSL__force_push.git
cd utiasDSL__force_push
docker build -t osrr/utiasdsl__force_push:demo .
docker run --rm --cpus=3 --memory=24g osrr/utiasdsl__force_push:demo              # 96 scenarios, about 9 min
mkdir -p <out> && chmod 777 <out>
docker run --rm --cpus=3 --memory=24g -e FULL=1 -v <out>:/out -e FORCE_PUSH_OUT=/out \
    osrr/utiasdsl__force_push:demo                                                # all 1458, about 2 h
docker run --rm --cpus=3 --memory=24g -e PYBULLET=stock osrr/utiasdsl__force_push:demo
docker run --rm --cpus=3 --memory=24g -e SIM_ARGS="--surface-mu 0.5" osrr/utiasdsl__force_push:demo
```

## Limitations / notes

- CPU only (`NVIDIA_VISIBLE_DEVICES=void`), 3 cores, at most 3 build jobs. No upstream file is changed.
- Not checked: all results of the real robot (Fig. 11 to 14, comparison with open-loop and dipole controllers). The
  simulations of footnote 2 were run for 96 scenarios each, not for the complete grid.
- The simulation has no noise: the same image gives identical trajectories. The Cylinder differs a little more from the
  paper than the Box (end points up to 0.37 m apart along the path with walls, Box 0.002 m). Different compiler or
  library versions? Not examined.
- "Converge" is not a number in the paper. After 300 s the Box on the curve without walls is still up to 0.16 m from the
  path, in our runs and in the paper's figure.
- The curves of the paper in `paper_fig6_fig7.npz` are the simplified lines of the PDF; if Matplotlib's default simplification
  was used (up to 1/9 point), they may be off by 16 mm in x in Fig. 6 and 23 to 37 mm in Fig. 7. Most of our distances are
  below that, so the figures cannot show a closer agreement.

## Reviewer note (2026-12-30)

- Computed again with separate code from the 1458 raw files: success flag true and 300 s in all; median distance to the paper's own curve per case 0.0021 to 0.0094 m (points every 5 cm, curves sampled every 5 mm), largest 0.114 m; in the other direction (paper to ours) medians 0.0022 to 0.0172 m.
- **Test of the matching.** Every third run was compared with all 243 curves of its panel. For the Box the own curve is among the four nearest ones in all 243 runs tested, and the nearest one in 181. For the Cylinder it is among the four nearest in 113 of 243, because many of its scenarios give almost the same curve. The median distance to the other curves is 0.16 to 0.28 m, so the small distances are not a product of the dense bundles.
- The stars of the paper are 0.2 to 8 mm from the nearest point of our runs. The largest final distances from the path are those of the table.
- The authors' script is loaded unchanged; the wrapper changes only what the log says. The criterion file is older than the first judged run.
- The overlay of all curves was looked at: no visible difference. `success` stands for the simulation study (Sec. VI); the robot experiments were not checked.

## Test of this branch

Branch `osrr-docker`, made from e330c8a (the current `main`), tested on 2026-12-31 on the computer of the replication, from a
fresh clone, with `docker build --no-cache` (3.5 minutes), 3 cores, no GPU.

**Changes against the files used above.**
- `docker/paper_fig6_fig7.npz` is smaller (32 kB instead of 315 kB). It has the curves of the 16 default scenarios of each
  case, and for each whole case the star and the largest final distance. The file with all 1458 curves is in the fork
  named under "How to reproduce"; `PAPER_CURVES=<file>` selects it.
- `docker/evaluate.py` reads both files. With `FULL=1` and the small file, C4 is judged for 16 of the 243 runs of each case;
  C1, C2 and C3 for all. No limit was changed. It also reads each run only once (4 s instead of about 2 minutes).
- `mobile_manipulation_central` is taken from its new address (learnsyslab), same commit.

**Tests.**
- Default demo: 29 of 29 checks, PASS, exit code 0. All 96 trajectories are bit-identical to the complete run. After it,
  only the faster reading in `evaluate.py` was changed; the new image gives the same evaluation, line by line, and a demo with
  6 scenarios passes. The complete grid was not simulated again.
- New `evaluate.py` with the 1458 stored runs: with all curves the same text as before, with the small file also 29 of 29.
- The authors' unit tests: 23 passed, and then Python aborted at its end (see below).
- All numbers of the result table were computed again from the raw files with separate code: success flag true in 1458 of
  1458 runs; median distance per case 0.0021 to 0.0094 m, largest 0.115 m. (The table has 0.0016 to 0.0091 m because the
  paper's curves are not sampled there.)
- End points of the Cylinder: more than 0.10 m from the paper's in 3 of 243 runs on the curve (largest 0.15 m), and in 6 of
  243 with walls (largest 0.37 m, scenario 237). All of them are within 0.02 m of the path.

**Questions examined.**
- *Requirements.* On Python 3.8, `pip install -r requirements.txt` stops at `matplotlib>=3.8.2`; `scipy>=1.11.4` has no version
  for 3.8 either. On Python 3.9 the file can be resolved. `osqp`, `seaborn`, `ipython` and `proxsuite` are used by the simulation
  and are neither in the file nor installed by its packages.
- *mobile_manipulation_central.* Its version of December 2025 (f3cf470) builds without changes, and four runs (Box with
  walls, Cylinder on the curve) are bit-identical to those with f33ff06.
- *ROS.* The simulation needs it for the imports only. With stand-ins for `rospy` and `geometry_msgs`, and only
  `smoothing.py` and `simulation.py` of mobile_manipulation_central, the same four runs are bit-identical without ROS.
- *Abort at the end of Python.* `clk`, a global `btClock` of `examples/Utils/ChromeTraceUtil.cpp`, is exported by both
  libBulletRobotics and libBulletExampleBrowserLib. Valgrind shows that it is freed twice, already with `import pybullet` alone;
  if Python aborts depends on the memory layout. The file is not touched by the authors' patch. The PyBullet of pip did not
  abort.

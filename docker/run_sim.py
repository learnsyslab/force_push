#!/usr/bin/env python3
"""Run the authors' pyb_simulation_many.py headless for one slider and one environment.

The script itself is not changed. Around it, this wrapper
  - passes --no-gui, and does not open an IPython shell when a scenario fails (the failure is recorded);
  - optionally keeps only a part of the values of Table II (--select), or changes the friction of floor and walls;
  - writes every finished scenario to its own file, so that an interrupted run is not lost;
  - counts the messages of the controllers instead of printing them;
  - at the end runs the authors' compute_simulation_extreme_points() and saves the authors' plot.
"""
import argparse
import collections
import contextlib
import os
import sys
import time

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import load_script, scenario_indices  # noqa: E402

MESSAGES = ("converge!", "correction!", "admittance!")


class CountingWriter:
    """Counts the frequent controller messages and passes on all other lines."""

    def __init__(self, stream):
        self.stream = stream
        self.counts = collections.Counter()
        self.line = ""

    def write(self, text):
        self.line += text
        *lines, self.line = self.line.split("\n")
        for line in lines:
            if line in MESSAGES:
                self.counts[line] += 1
            else:
                self.stream.write(line + "\n")
        return len(text)

    def flush(self):
        self.stream.flush()


def yaw(quat):
    """Rotation about the vertical axis of quaternions (x, y, z, w)."""
    x, y, z, w = np.asarray(quat).T
    return np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--slider", choices=["box", "circle"], required=True)
    parser.add_argument(
        "--environment", choices=["straight", "corner", "corridor"], required=True
    )
    parser.add_argument("--out", required=True, help="Directory for the results.")
    parser.add_argument(
        "--select",
        default="012,012,012,012,012",
        help="Positions of the values of Table II to use: inertia, contact friction, y0, theta0, s0.",
    )
    parser.add_argument("--surface-mu", type=float, help="Friction of floor and walls.")
    parser.add_argument("--stiffness", type=float)
    parser.add_argument("--damping", type=float)
    args = parser.parse_args()

    script = load_script()
    fp = script.fp
    selection = [[int(c) for c in part] for part in args.select.split(",")]
    indices = scenario_indices(selection)
    script.I_mask = [i in selection[0] for i in range(3)]
    script.μ0s = [script.μ0s[i] for i in selection[1]]
    script.y0s = [script.y0s[i] for i in selection[2]]
    script.θ0s = [script.θ0s[i] for i in selection[3]]
    script.s0s = [script.s0s[i] for i in selection[4]]
    if args.surface_mu is not None:
        script.SURFACE_MU = script.OBSTACLE_MU = args.surface_mu

    case = f"{args.slider}_{args.environment}"
    out = os.path.join(args.out, case)
    os.makedirs(out, exist_ok=True)
    print(f"PyBullet: {script.pyb.__file__}")

    original_simulate = script.simulate
    writer = CountingWriter(sys.stdout)
    done = []

    def simulate_and_save(*sim_args):
        before = writer.counts.copy()
        start = time.perf_counter()
        result = original_simulate(*sim_args)
        wall = time.perf_counter() - start
        ts, r_pw, r_sw, quat, _, success, forces, in_contacts = result
        first = int(np.argmax(in_contacts))
        counts = writer.counts - before
        np.savez_compressed(
            os.path.join(out, f"{indices[len(done)]:03d}.npz"),
            slider=r_sw[:, :2],
            yaw=yaw(quat),
            pusher=r_pw[:, :2].astype(np.float32),
            force=np.linalg.norm(forces[:, :2], axis=1).astype(np.float32),
            max_height_change=np.abs(r_sw[:, 2] - r_sw[0, 2]).max(),
            contact=np.array(in_contacts),
            first_contact=first,
            duration=ts[-1] - ts[first],
            success=success,
            messages=[counts[m] for m in MESSAGES],
            wall=wall,
        )
        done.append(wall)
        return result

    captured = {}
    original_plot = fp.plot_simulation_results

    def capture(data):
        captured.update(data)
        original_plot(data)

    script.simulate = simulate_and_save
    script.IPython.embed = lambda: None
    fp.plot_simulation_results = capture

    sys.argv = [
        "pyb_simulation_many.py", "--no-gui",
        "--slider", args.slider, "--environment", args.environment,
    ]  # fmt: skip
    if args.stiffness is not None:
        sys.argv += ["--stiffness", str(args.stiffness)]
    if args.damping is not None:
        sys.argv += ["--damping", str(args.damping)]
    with contextlib.redirect_stdout(writer):
        script.main()

    results = fp.compute_simulation_extreme_points(captured)
    max_dev = results["max_deviation_info"]
    plt.plot(*max_dev.point, "*", color="k", markersize=10)
    plt.savefig(os.path.join(args.out, case + ".png"), dpi=200)
    np.savez(
        os.path.join(args.out, case + "_summary.npz"),
        indices=indices,
        successes=captured["successes"],
        max_deviation=max_dev.distance,
        max_deviation_point=max_dev.point,
        max_deviation_index=indices[max_dev.index],
        completion_fractions=results["completion_fractions"],
        push_speed=captured["push_speed"],
        duration=captured["duration"],
    )
    print(
        f"[{case}] {sum(captured['successes'])} of {len(indices)} scenarios without failure, "
        f"{np.mean(done):.1f} s per scenario ({min(done):.1f} to {max(done):.1f}); "
        f"messages {dict(writer.counts)}"
    )


if __name__ == "__main__":
    main()
    # The CMake build of Bullet has the static clock of ChromeTraceUtil.cpp in two shared libraries, and it is destroyed
    # twice when Python ends. Python then sometimes aborts ("malloc_consolidate(): invalid chunk size"), also without a
    # simulation. All results are saved here: end without the unloading.
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)

#!/usr/bin/env python3
"""Compare the results of run_sim.py with Fig. 6, 7, 8 and 9 of the paper (criterion C1 to C6).

The curves of the paper were read from the vector graphics of arXiv 2401.17517v2: 243 per panel, in the loop order of
the authors' script. paper_fig6_fig7.npz has those of the 16 default scenarios of every panel, and for the whole panel
the star and the largest final distance from the path. With FULL=1, C4 is judged for these 16 scenarios, unless
PAPER_CURVES names a file with all 243. The distances between curves are a measure of this evaluation, not of the paper.
"""
import argparse
import csv
import os

import numpy as np

from common import CASES, load_script

HERE = os.path.dirname(os.path.abspath(__file__))
STEP = 0.05  # m, spacing of the points at which our trajectories are compared
FIG8 = {"fig8_mu0": 81, "fig8_mu1": 135}  # scenario numbers: uniform inertia, y0 -0.4, theta0 -pi/8, s0 -0.4
FIG9 = 81
HALF_EDGE = 0.5  # m, half side length of the box


class Checks:
    def __init__(self):
        self.results = []

    def __call__(self, ok, text):
        self.results.append(bool(ok))
        print(f"  {'ok  ' if ok else 'FAIL'} {text}")


def resample(xy):
    """Points every STEP metres of arc length, with the first and last point."""
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
    grid = np.append(np.arange(0, arc[-1], STEP), arc[-1])
    return np.column_stack([np.interp(grid, arc, xy[:, k]) for k in (0, 1)])


def distance_to_polyline(points, line):
    """Distance of every point to the nearest point of a polyline."""
    a, d = line[:-1], np.diff(line, axis=0)
    rel = points[:, None, :] - a[None]
    length2 = np.maximum((d**2).sum(1), 1e-18)
    t = np.clip((rel * d[None]).sum(2) / length2, 0, 1)
    return np.linalg.norm(rel - t[..., None] * d[None], axis=2).min(1)


def deviation(path, xy):
    return max(path.compute_closest_point_info(p).deviation for p in xy)


def contact_in_slider_frame(run, k):
    """Position of the pusher centre in the frame of the slider at control step k."""
    c, s = np.cos(run["yaw"][k]), np.sin(run["yaw"][k])
    dx, dy = run["pusher"][k] - run["slider"][k]
    return np.array([c * dx + s * dy, -s * dx + c * dy])


def edge(p):
    """Edge of the box that is touched, by the dominant coordinate."""
    if abs(p[0]) >= abs(p[1]):
        return "-x" if p[0] < 0 else "+x"
    return "-y" if p[1] < 0 else "+y"


def last_contact(run):
    return int(np.flatnonzero(run["contact"])[-1])


def pose_differences(run, poses):
    """Distance of the slider poses drawn in a figure to our trajectory, and yaw difference at the nearest point."""
    dist, dyaw = [], []
    for x, y, theta in poses:
        d = np.linalg.norm(run["slider"] - [x, y], axis=1)
        k = int(np.argmin(d))
        dist.append(d[k])
        # the figure does not tell the edges of the square apart by angle: compare modulo a quarter turn
        diff = run["yaw"][k] - theta
        dyaw.append(abs((diff + np.pi / 4) % (np.pi / 2) - np.pi / 4))
    return np.array(dist), np.degrees(dyaw)


def evaluate_case(case, out, paper, path, check):
    print(f"{case}:")
    summary = np.load(os.path.join(out, case + "_summary.npz"))
    indices = summary["indices"]
    runs = [np.load(os.path.join(out, case, f"{i:03d}.npz")) for i in indices]
    full = len(indices) == 243
    split = np.split(paper[case + "_xy"], np.cumsum(paper[case + "_len"])[:-1])
    # numbers of the scenarios of the file; a file without "index" has all 243
    numbers = paper["index"] if "index" in paper.files else np.arange(len(split))
    curve_of = {int(i): c.astype(float) for i, c in zip(numbers, split)}
    compared = [(i, r, curve_of[i]) for i, r in zip(indices.tolist(), runs) if i in curve_of]
    walls = case.endswith("corridor")

    ok = [bool(r["success"]) and np.isclose(r["duration"], summary["duration"]) for r in runs]
    check(all(ok), f"C1 {sum(ok)} of {len(ok)} scenarios without failure for {float(summary['duration']):.0f} s")

    # in the paper the largest final distance of the whole panel
    final = [path.compute_closest_point_info(r["slider"][-1]).deviation for r in runs]
    if case + "_final" in paper.files:
        paper_final = float(paper[case + "_final"])
    else:
        paper_final = max(path.compute_closest_point_info(c[-1]).deviation for c in curve_of.values())
    check(
        max(final) <= paper_final + 0.05,
        f"C2 largest final distance from the path {max(final):.4f} m (paper {paper_final:.4f})",
    )

    limit = 0.25 if walls else 0.10
    ours = float(summary["max_deviation"])
    if full:
        star = paper[case + "_star"].astype(float)
        ref = path.compute_closest_point_info(star).deviation
        where = f" at {np.round(summary['max_deviation_point'], 2)} (star {np.round(star, 2)})"
    elif len(compared) == len(runs):
        ref = max(deviation(path, c) for _, _, c in compared)
        where = " (curves of the same scenarios)"
    else:
        ref = None
    if ref is None:
        print(f"  --   C3 not judged: no curves of the paper for some of the scenarios; maximum deviation {ours:.3f} m")
    else:
        check(abs(ours - ref) <= limit, f"C3 maximum deviation {ours:.3f} m, paper {ref:.3f}{where}")

    if not compared:
        print("  --   C4 not judged: no curves of the paper for these scenarios")
        return
    d = np.array([distance_to_polyline(resample(r["slider"]), c).mean() for _, r, c in compared])
    end = np.array([np.linalg.norm(r["slider"][-1] - c[-1]) for _, r, c in compared])
    median = np.median(d)
    within = np.mean(d <= 0.10)
    good = median <= 0.10 if walls else median <= 0.03 and within >= 0.95
    check(
        good,
        f"C4 distance to the curve of the paper: median {median:.4f} m, {100 * within:.1f} % within 0.10 m, "
        f"largest {d.max():.3f} m (scenario {compared[np.argmax(d)][0]}); {len(d)} of {len(runs)} runs compared",
    )
    fractions = summary["completion_fractions"]
    messages = np.array([r["messages"] for r in runs])
    print(
        f"       end point: median distance {np.median(end):.4f} m, largest {end.max():.3f} m; completion "
        f"{fractions.mean():.3f} +- {fractions.std():.3f}, worst {fractions.min():.3f}"
    )
    print(
        f"       runs with contact recovery {np.sum(messages[:, 0] > 0)}, with obstacle correction "
        f"{np.sum(messages[:, 1] > 0)}, with admittance {np.sum(messages[:, 2] > 0)}"
    )
    np.savetxt(
        os.path.join(out, case + "_curves.csv"),
        np.column_stack([[i for i, _, _ in compared], d, end]),
        fmt=["%d", "%.5f", "%.5f"],
        delimiter=",",
        header="scenario,mean_distance_to_paper_curve,end_point_distance",
        comments="",
    )


def evaluate_samples(out, check):
    with open(os.path.join(HERE, "paper_fig8_fig9.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    poses = {}
    for row in rows:
        poses.setdefault(row["panel"], []).append([float(row[k]) for k in ("slider_x", "slider_y", "slider_theta")])

    for panel, number in FIG8.items():
        name = os.path.join(out, "box_straight", f"{number:03d}.npz")
        if not os.path.exists(name):
            print(f"{panel}: scenario {number} was not run")
            continue
        print(f"{panel} (box_straight, scenario {number}):")
        run = dict(np.load(name))  # read every array only once
        first = contact_in_slider_frame(run, int(run["first_contact"]))
        last = contact_in_slider_frame(run, last_contact(run))
        text = f"contact edge {edge(first)} to {edge(last)}, position along it {first[1]:.3f} to {last[1]:.3f} m"
        if panel == "fig8_mu0":
            check(edge(last) == "-x" and abs(last[1]) <= 0.05, f"C5 {text} (paper: slides to the centre)")
        else:
            check(edge(last) == "-x" and abs(last[1] - first[1]) < 0.05, f"C5 {text} (paper: does not slide)")
        dist, dyaw = pose_differences(run, poses[panel])
        check(
            dist.max() <= 0.10,
            f"C5 {len(dist)} poses of the figure: largest distance {dist.max():.3f} m, yaw difference {dyaw.max():.1f} deg",
        )

    name = os.path.join(out, "box_corridor", f"{FIG9:03d}.npz")
    if not os.path.exists(name):
        print(f"fig9: scenario {FIG9} was not run")
        return
    print(f"fig9 (box_corridor, scenario {FIG9}):")
    run = dict(np.load(name))  # read every array only once
    contacts = np.flatnonzero(run["contact"])
    edges = [edge(contact_in_slider_frame(run, k)) for k in contacts]
    # the edge at the first moment is given by the start position; later ones by the position between the contacts
    changes = [(edges[0], int(contacts[0]))]
    changes += [(b, int(contacts[i + 1])) for i, (a, b) in enumerate(zip(edges, edges[1:])) if a != b]
    listed = ", ".join(f"{e} from {k / 100:.1f} s" for e, k in changes[:6])
    check(edges[-1] != edges[0], f"C6 contact edges: {listed} (paper: switches edges after the wall)")
    dist, dyaw = pose_differences(run, poses["fig9"])
    print(f"       {len(dist)} poses of the figure: largest distance {dist.max():.3f} m, yaw difference {dyaw.max():.1f} deg")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", help="Directory with the results of run_sim.py.")
    args = parser.parse_args()

    script = load_script()
    paths = {
        "straight": script.setup_straight_path()[0],
        "corner": script.setup_corner_path(corridor=False)[0],
        "corridor": script.setup_corner_path(corridor=False)[0],
    }
    paper = np.load(os.environ.get("PAPER_CURVES") or os.path.join(HERE, "paper_fig6_fig7.npz"))
    check = Checks()
    for slider, env in CASES:
        case = f"{slider}_{env}"
        if os.path.exists(os.path.join(args.out, case + "_summary.npz")):
            evaluate_case(case, args.out, paper, paths[env], check)
        else:
            check(False, f"{case}: no complete result")
    evaluate_samples(args.out, check)

    passed = all(check.results)
    print(f"[demo] {sum(check.results)} of {len(check.results)} checks ok")
    print(f"[demo] RESULT: {'PASS' if passed else 'FAIL'}", flush=True)
    os._exit(0 if passed else 1)  # as in run_sim.py: without unloading PyBullet


if __name__ == "__main__":
    main()

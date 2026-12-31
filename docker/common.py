"""Helpers shared by run_sim.py and evaluate.py."""
import importlib.util
import itertools
import os

CASES = [
    (slider, env)
    for env in ("straight", "corner", "corridor")
    for slider in ("circle", "box")
]
SCRIPT = os.path.join(
    os.environ.get("FORCE_PUSH_DIR", "/home/pusher/catkin_ws/src/force_push"),
    "scripts/simulation/pyb_simulation_many.py",
)


def load_script():
    """Load the authors' pyb_simulation_many.py, unchanged, as a module."""
    spec = importlib.util.spec_from_file_location("pyb_simulation_many", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scenario_indices(selection):
    """Numbers of the selected scenarios in the authors' loop order (0 to 242).

    selection has the chosen positions (0, 1, 2) for inertia, contact friction, y0, theta0 and s0.
    """
    return [
        81 * i + 27 * mu + 9 * y + 3 * th + s
        for i, mu, y, th, s in itertools.product(*selection)
    ]

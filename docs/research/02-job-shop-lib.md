# job_shop_lib v1.7.2 — API Research Report

**Project:** JSSP Workbench — research note `02`
**Date of research:** 2026-11-29
**Subject:** [`job_shop_lib`](https://pypi.org/project/job-shop-lib/) (PyPI distribution name: `job-shop-lib`), GitHub: [`Pabloo22/job_shop_lib`](https://github.com/Pabloo22/job_shop_lib)

> **Verification method:** All signatures below were verified two ways: (1) against the source at the exact `v1.7.2` Git tag (`https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/...`), and (2) against a clean `pip install job-shop-lib==1.7.2` venv (Python 3.12) where every code snippet in Section 7 was executed successfully. Anything not verifiable that way is explicitly flagged.

---

## 1. Package identity (PyPI)

| Field | Value | Source |
|---|---|---|
| Latest version | **1.7.2** | [PyPI JSON API](https://pypi.org/pypi/job-shop-lib/json) (`info.version`) |
| 1.7.2 exists? | **Yes** — uploaded to PyPI **2026-10-08** (17:33 UTC) | [PyPI JSON API](https://pypi.org/pypi/job-shop-lib/json) (`releases["1.7.2"]` upload_time) |
| Python support | **`>=3.10, <4.0`** (classifiers list 3.10, 3.11, 3.12) | [PyPI JSON API](https://pypi.org/pypi/job-shop-lib/json) (`info.requires_python`) |
| License | **MIT** (both PyPI metadata and `LICENSE` in repo) | [PyPI JSON API](https://pypi.org/pypi/job-shop-lib/json); [github.com/Pabloo22/job_shop_lib](https://github.com/Pabloo22/job_shop_lib) |
| Dependencies (all mandatory, verbatim from `requires_dist`) | `ortools<9.13,>=9.9`, `matplotlib<4,>=3`, `pyarrow<21,>=15`, `networkx<4,>=3`, `imageio[ffmpeg]<3.0.0,>=2.34.1`, `numpy<3.0.0,>=1.26.4`, `gymnasium<2.0.0,>=1.0.0`, `simanneal<0.6.0,>=0.5.0` | [PyPI JSON API](https://pypi.org/pypi/job-shop-lib/json) |
| Extras | **Only one extra: `pygraphviz`** (`pygraphviz>=1.12,<2.0`). **No plotly extra, no ortools extra** — OR-Tools is a hard dependency and visualization uses matplotlib. | [PyPI JSON API](https://pypi.org/pypi/job-shop-lib/json); `pyproject.toml` at `v1.7.2` ([raw](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/pyproject.toml)) |

### Release history (recent)

PyPI upload dates from the [PyPI JSON API](https://pypi.org/pypi/job-shop-lib/json); GitHub release dates from the [GitHub releases API](https://api.github.com/repos/Pabloo22/job_shop_lib/releases):

| Version | PyPI upload (UTC) | GitHub release published | Notes |
|---|---|---|---|
| 1.6.0 | 2025-08-18 | 2025-08-18 | New `metaheuristics` module (simulated annealing), `Schedule` refactor with critical-path support ([release notes](https://github.com/Pabloo22/job_shop_lib/releases)) |
| 1.6.1 | 2025-08-22 | 2025-08-22 | Windows OR-Tools dependency fix (#72); faster `Schedule.critical_path()` (#68) |
| **1.7.0** | 2025-10-01 | 2025-09-13 | See Section 6 |
| **1.7.1** | 2026-09-22 | 2026-09-22 | Fixes #90 — Dispatcher cache mutation bug |
| **1.7.2** | **2026-10-08** | **2026-10-08** | Fixes `get_breakdown_calculator` bug (PR #92) |

Note: the GitHub release for v1.7.0 was published 2025-09-13 but the PyPI files were uploaded 2025-10-01 — use 2025-10-01 as the effective release date.

There is a GitHub tag `v1.7.2` ([tags API](https://api.github.com/repos/Pabloo22/job_shop_lib/tags)); `main` currently equals the 1.7.2 state (`pyproject.toml` on main says `version = "1.7.2"` — [raw](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/main/pyproject.toml)).

**Docs site:** <https://job-shop-lib.readthedocs.io/en/latest/> and `/en/stable/` both resolve (HTTP 200). API reference built with Sphinx (`automodule`/`autosummary`) — see `docs/source/api/*.rst` in the repo ([tree](https://api.github.com/repos/Pabloo22/job_shop_lib/git/trees/main?recursive=1)).

---

## 2. Core API — `job_shop_lib` (top level)

Top-level `__init__.py` exports ([source at v1.7.2](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/__init__.py)):

```python
__all__ = ["Operation", "JobShopInstance", "ScheduledOperation", "Schedule",
           "Solver", "BaseSolver", "__version__"]
```

```python
from job_shop_lib import JobShopInstance, Operation, Schedule, ScheduledOperation, BaseSolver
```

### 2.1 `JobShopInstance` ([source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/_job_shop_instance.py))

```python
class JobShopInstance:
    def __init__(
        self,
        jobs: list[list[Operation]],
        name: str = "JobShopInstance",
        set_operation_attributes: bool = True,
        **metadata: Any,
    )
```

- `jobs`: list of jobs, each a list of `Operation` objects.
- `name`: instance name string.
- `**metadata`: arbitrary extras (e.g. optimum / lower_bound / upper_bound). Passing release/deadline/due-date matrices here triggers a `DeprecationWarning` (use `from_matrices` instead).

**Class constructors (classmethods):**

```python
@classmethod
def from_matrices(
    cls,
    duration_matrix: list[list[int]],
    machines_matrix: list[list[list[int]]] | list[list[int]],
    name: str = "JobShopInstance",
    metadata: dict[str, Any] | None = None,
    release_dates_matrix: list[list[int]] | None = None,
    deadlines_matrix: list[list[int | None]] | None = None,
    due_dates_matrix: list[list[int | None]] | None = None,
) -> JobShopInstance

@classmethod
def from_taillard_file(
    cls,
    file_path: os.PathLike | str | bytes,
    encoding: str = "utf-8",
    comment_symbol: str = "#",
    name: str | None = None,
    **metadata: Any,
) -> JobShopInstance
```
(Signatures confirmed live via `inspect.signature` on the installed 1.7.2.)

**Key properties** (all `functools.cached_property` unless noted):

- `num_jobs` (`@property`) — number of jobs.
- `num_machines` — "Computed as the maximum machine id present in the instance plus one."
- `num_operations` — total operations.
- `duration_matrix` — `list[list[int]]` of durations. **`durations_matrix` is the deprecated alias** (emits `DeprecationWarning`, verified live; renamed in 1.7.0 for naming consistency — [release notes](https://github.com/Pabloo22/job_shop_lib/releases)).
- `machines_matrix` — `list[list[int]]` for non-flexible instances (verified: `ft06.machines_matrix[:1] == [[2, 0, 1, 3, 5, 4]]`); 3D `list[list[list[int]]]` when flexible.
- `duration_matrix_array` / `machines_matrix_array` — numpy views (padded with `np.nan` when jobs have different lengths).
- `is_flexible` — `True` if any operation has >1 machine.
- `operations_by_machine` — i-th list = operations processable on machine i.
- `max_duration`, `max_duration_per_job`, `max_duration_per_machine`.
- `job_durations`, `machine_loads`, `total_duration` — workload aggregates.
- `release_dates_matrix`, `deadlines_matrix`, `due_dates_matrix` + `_array` variants and `has_release_dates` / `has_deadlines` / `has_due_dates`.
- `metadata` — dict (e.g. `{'optimum': 55, 'upper_bound': 55, 'lower_bound': 55, 'reference': '...'}` for ft06, verified live).

**Other methods:** `to_dict()`, `set_operation_attributes()` (sets `job_id`, `position_in_job`, `operation_id` on every operation), plus pickle/dict round-tripping.

### 2.2 `Operation` ([source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/_operation.py))

```python
class Operation:  # uses __slots__
    def __init__(
        self,
        machines: int | list[int],
        duration: int,
        release_date: int = 0,
        deadline: int | None = None,
        due_date: int | None = None,
    )
```

- **The constructor field is `machines`** — an `int` (single machine id) or `list[int]` (flexible operation). There is **no `machine_ids` attribute and no `duration_machine_pairs`**.
- Slots/attributes: `machines` (`list[int]` after init), `duration`, `release_date`, `deadline`, `due_date`, and the identity fields assigned by `JobShopInstance.set_operation_attributes()`: `job_id`, `position_in_job`, `operation_id` (all `-1` until initialized).
- **Property:** `machine_id` — returns the single machine id; raises `ValidationError` if the operation has multiple machines (verified live: `Operation(2, 3).machine_id == 2`).
- **Method:** `is_initialized() -> bool` — `True` when `job_id`, `position_in_job`, `operation_id` are all set.
- Implements `__hash__`, `__eq__`, `__repr__`.

### 2.3 `Schedule` and `ScheduledOperation` ([source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/_schedule.py))

```python
class Schedule:
    def __init__(
        self,
        instance: JobShopInstance,
        schedule: list[list[ScheduledOperation]] | None = None,
        **metadata: Any,
    )
```

- Representation: **one list of `ScheduledOperation` per machine** (index = machine id), in execution order.
- **`makespan()` is a method, not a property** — end time of the latest-finishing operation (0 if empty). Verified: `Schedule.makespan` is a routine; `sched.makespan()` on ft06.
- `is_complete()` — also a **method** (True when all operations are scheduled).
- `add(scheduled_operation: ScheduledOperation)` — appends to the machine list; validates machine-order (no overlapping start times on that machine) but, per docstring, "In favor of performance, this method does not checks precedence constraints."
- `check_schedule(schedule: list[list[ScheduledOperation]])` — `@staticmethod` validation: each operation's machine id matches its list position and start times don't overlap on a machine; raises `ValidationError`. Called on init and by the `schedule` property setter.
- `job_sequences() -> list[list[int]]` — per-machine lists of **job ids** (verified: e.g. `[[0, 3, 5, 2, 4, 1], ...]` for ft06/SPT).
- `critical_path() -> list[ScheduledOperation]` — backtrack from the makespan operation through job/machine predecessors (made more efficient in 1.6.1).
- `from_job_sequences(instance, job_sequences, dispatcher=None)` (classmethod), `from_dict(...)`, `to_dict()`, `copy()`, `reset()`, `__eq__`.

`ScheduledOperation` (top-level export): fields `operation` (the `Operation`), `machine_id`, `start_time`; properties `end_time == start_time + operation.duration`. Live repr: `S-Op(operation=O(m=0, d=3, j=0, p=1), start_time=6, machine_id=0)`.

---

## 3. Benchmarking — `job_shop_lib.benchmarking`

Public API ([`__init__.py`](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/benchmarking/__init__.py), [`_load_benchmark.py`](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/benchmarking/_load_benchmark.py)):

```python
from job_shop_lib.benchmarking import (
    load_benchmark_instance,      # (name: str) -> JobShopInstance
    load_all_benchmark_instances, # () -> dict[str, JobShopInstance]  (functools.cache'd)
    load_benchmark_json,          # () -> dict[str, dict[str, Any]]   (raw JSON, cached)
    load_benchmark_group,         # (group_prefix: str) -> list[JobShopInstance]  # NEW in 1.7.0
)
```

- **There is no `parse_taillard_file` / `load_job_shop_instance` / `load_benchmark_set` in this module.** Taillard parsing lives on the instance class: `JobShopInstance.from_taillard_file(...)` (Section 2.1). The v1.7.2 package also ships `tests/ft06.txt` in Taillard format for testing.
- `load_benchmark_instance("ft06")` → builds via `JobShopInstance.from_matrices(duration_matrix, machines_matrix, name, metadata)`.
- `load_benchmark_group("ta")` returns all 80 `ta01`–`ta80` instances (verified live: `len == 80`).
- **162 instances bundled** in `benchmark_instances.json` (464 KB, verified live): `abz5–9` (5), `ft06/ft10/ft20` (3), `la01–40` (40), `orb01–10` (10), `swv01–20` (20), `yn1–4` (4), `ta01–80` (80). Note the module docstring writes "swb01-20", but the actual keys are `swv01`–`swv20` (verified live; minor doc typo).
- Each instance's `metadata` carries `optimum` (`int | None`), `lower_bound`, `upper_bound`, `reference`, updated from [thomasWeise/jsspInstancesAndResults](https://github.com/thomasWeise/jsspInstancesAndResults). Example (verified live):

  ```python
  ft06.metadata == {'optimum': 55, 'upper_bound': 55, 'lower_bound': 55,
                    'reference': "J.F. Muth, G.L. Thompson. 'Industrial scheduling.', Englewood Cliffs, NJ, Prentice-Hall, 1963."}
  ```

---

## 4. Visualization — `job_shop_lib.visualization`

### 4.1 Key finding: matplotlib, NOT Plotly

**There is no `create_gantt_chart` function in v1.7.2 and no Plotly anywhere.** The Gantt charting is matplotlib-based and has been since v1.0.0 (1.0.0's `requires_dist` already had `matplotlib`, no `plotly` — [PyPI 1.0.0 JSON](https://pypi.org/pypi/job-shop-lib/1.0.0/json)). Verified live on the installed 1.7.2: `import plotly` raises `ImportError`; plotly is not a dependency of any 1.x release.

The correct import path is the **subpackage** `job_shop_lib.visualization.gantt` (the intermediate `job_shop_lib/visualization/__init__.py` is a 0-byte empty file — confirmed by [raw file size](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/visualization/__init__.py) and by live `ImportError`):

```python
from job_shop_lib.visualization.gantt import (
    plot_gantt_chart,               # static chart
    create_gantt_chart_gif,         # animated GIF of the schedule being built
    create_gantt_chart_video,       # animated MP4
    create_gantt_chart_frames,      # just the PNG frames
    get_partial_gantt_chart_plotter,# factory for partial-chart plot functions
    create_gif_from_frames,         # imageio-based assembler
    create_video_from_frames,       # imageio-ffmpeg-based assembler
    GanttChartCreator,              # facade class
    PartialGanttChartPlotter,       # Protocol (typing)
    PartialGanttChartPlotterConfig, # TypedDict
    GifConfig,                      # TypedDict
    VideoConfig,                    # TypedDict
)
```

(Graph plotting is the sibling subpackage: `from job_shop_lib.visualization.graphs import plot_disjunctive_graph, plot_resource_task_graph`; graph builders are in `job_shop_lib.graphs`. PyGraphViz is optional/recommended there — hence the one extra.)

### 4.2 `plot_gantt_chart` ([source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/visualization/gantt/_plot_gantt_chart.py))

Exact signature (verified live via `inspect.signature`):

```python
def plot_gantt_chart(
    schedule: Schedule,
    title: str | None = None,
    cmap_name: str = "viridis",
    xlim: int | None = None,
    number_of_x_ticks: int = 15,
    job_labels: list[str] | None = None,
    machine_labels: list[str] | None = None,
    legend_title: str = "",
    x_label: str = "Time units",
    y_label: str = "Machines",
) -> tuple[matplotlib.figure.Figure, matplotlib.axes.Axes]
```

Docstring (quoted from source): *"This function generates a Gantt chart that visualizes the schedule of jobs across multiple machines."* / *"Each job is represented with a unique color, and operations are plotted as bars on the corresponding machines over time."* / *"The last tick on the x-axis always represents the makespan for easy identification of the completion time."* Static only — bars are drawn with `ax.broken_barh([(start_time, duration)], ...)`. It takes a **`Schedule`** (not an instance — passing an instance raises `AttributeError`, verified live).

### 4.3 Animation support — YES, frame-based GIF/MP4 (not Plotly frames)

Animation exists but is implemented as **matplotlib PNG frames assembled by `imageio`** (GIF via `imageio.mimsave(..., fps=fps, loop=loop)`, MP4 via `imageio[ffmpeg]`), not as Plotly animation frames. Exact signatures ([source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/visualization/gantt/_gantt_chart_video_and_gif_creation.py), verified live):

```python
def get_partial_gantt_chart_plotter(
    title: str | None = None,
    cmap: str = "viridis",
    show_available_operations: bool = False,
    **kwargs: Any,
) -> PartialGanttChartPlotter:
    """Returns a function that plots a Gantt chart for an unfinished schedule."""

def create_gantt_chart_gif(
    instance: JobShopInstance,
    gif_path: str | None = None,           # default: f"{instance.name}_gantt_chart.gif"
    solver: DispatchingRuleSolver | None = None,
    plot_function: PartialGanttChartPlotter | None = None,
    fps: int = 1,
    remove_frames: bool = True,
    frames_dir: str | None = None,
    plot_current_time: bool = True,
    schedule_history: Sequence[ScheduledOperation] | None = None,
) -> None:
    """Creates a GIF of the schedule being built."""

def create_gantt_chart_video(
    instance: JobShopInstance,
    video_path: str | None = None,         # default: f"{instance.name}_gantt_chart.mp4"
    solver: DispatchingRuleSolver | None = None,
    plot_function: PartialGanttChartPlotter | None = None,
    fps: int = 1,
    remove_frames: bool = True,
    frames_dir: str | None = None,
    plot_current_time: bool = True,
    schedule_history: Sequence[ScheduledOperation] | None = None,
) -> None:
    """Creates a video of the schedule being built."""

def create_gantt_chart_frames(
    frames_dir: str,
    instance: JobShopInstance,
    solver: DispatchingRuleSolver | None,
    plot_function: PartialGanttChartPlotter,
    plot_current_time: bool = True,
    schedule_history: Sequence[ScheduledOperation] | None = None,
) -> None: ...

def create_gif_from_frames(frames_dir: str, gif_path: str, fps: int, loop: int = 0) -> None: ...
def create_video_from_frames(frames_dir: str, video_path: str, fps: int, macro_block_size: int = 16) -> None: ...
```

`create_gantt_chart_gif/video` accept **either** `solver` **or** `schedule_history` (a `Sequence[ScheduledOperation]`), never both; passing neither or both raises `ValidationError`. When a `solver` is given it replays the solve through a `HistoryObserver` to capture the step-by-step history, then renders one frame per dispatch with an optional red dashed "current time" line (`plot_current_time=True`). Frames default to `<name>_gantt_chart_frames/` and are deleted unless `remove_frames=False`. **This whole pipeline needs no extra install** — `matplotlib` and `imageio[ffmpeg]` are core dependencies (only the `pygraphviz` extra exists).

### 4.4 `GanttChartCreator` facade ([source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/visualization/gantt/_gantt_chart_creator.py))

Class docstring: *"Facade class that centralizes the creation of Gantt charts, videos and GIFs. It leverages a `HistoryObserver` to keep track of the operations being scheduled..."*

```python
class GanttChartCreator:
    def __init__(
        self,
        dispatcher: Dispatcher,
        partial_gantt_chart_plotter_config: PartialGanttChartPlotterConfig | None = None,
        gif_config: GifConfig | None = None,
        video_config: VideoConfig | None = None,
    )

    def plot_gantt_chart(self) -> matplotlib.figure.Figure   # current partial schedule
    def create_gif(self) -> None                             # NO args; uses gif_config from __init__
    def create_video(self) -> None                           # NO args; uses video_config from __init__
```

- It **auto-registers a `HistoryObserver`** via `dispatcher.create_or_get_observer(HistoryObserver)` — observers are singletons, so manually constructing a second `HistoryObserver(dispatcher)` raises `ValidationError: An observer of type HistoryObserver already exists...` (hit live).
- Config TypedDicts (`total=False`):
  - `PartialGanttChartPlotterConfig`: `title`, `cmap`, `show_available_operations`
  - `GifConfig`: `gif_path`, `fps` (default 1), `remove_frames`, `frames_dir`, `plot_current_time`
  - `VideoConfig`: `video_path`, `fps`, `remove_frames`, `frames_dir`, `plot_current_time`
- Verified live: GIF produced both via `create_gantt_chart_gif(instance=ft06, solver=..., fps=4)` (240 KB) and via `GanttChartCreator(dispatcher, gif_config={'gif_path': ..., 'fps': 4})` + `creator.create_gif()` (218 KB).

### 4.5 README warning (stale docs)

The [README](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/README.md) examples use import paths that **do not work on v1.7.2** (verified live, both raise `ImportError`):

- `from job_shop_lib.visualization import plot_gantt_chart, create_gif, plot_gantt_chart_wrapper` — FAILS (`visualization/__init__.py` is empty; `create_gif` and `plot_gantt_chart_wrapper` were renamed long ago to `create_gantt_chart_gif` and `get_partial_gantt_chart_plotter` — those old names don't exist anywhere in the v1.7.2 code, though a stale docstring cross-reference to `plot_gantt_chart_wrapper` survives in `_gantt_chart_video_and_gif_creation.py`).
- `from job_shop_lib.dispatching import DispatchingRuleSolver, DispatchingRule` — FAILS (`DispatchingRuleSolver` lives in `job_shop_lib.dispatching.rules`; there is no `DispatchingRule` alias — the enum is `DispatchingRuleType`).

The official Sphinx tutorial notebooks use the correct paths (e.g. `from job_shop_lib.visualization.gantt import plot_gantt_chart` in [docs/source/tutorial/02-Solving-the-Problem.ipynb](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/docs/source/tutorial/02-Solving-the-Problem.ipynb)) and match what I verified live. Trust the docs/tutorial, not the README.

---

## 5. Dispatching — `job_shop_lib.dispatching`

Module docstring: *"Dispatching refers to the decision-making process of selecting which job should be processed next on a particular machine when that machine becomes available."* ([`__init__.py`](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/dispatching/__init__.py))

### 5.1 `Dispatcher` ([source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/dispatching/_dispatcher.py), verified live)

```python
class Dispatcher:
    def __init__(
        self,
        instance: JobShopInstance,
        ready_operations_filter: Callable[[Dispatcher, list[Operation]], list[Operation]] | None = None,
        start_time_calculator: StartTimeCalculator = no_setup_time_calculator,
    ) -> None

    def dispatch(self, operation: Operation, machine_id: int | None = None) -> None
    def subscribe(self, observer: DispatcherObserver) -> None
    def unsubscribe(self, observer: DispatcherObserver) -> None
    def reset(self) -> None
    def create_or_get_observer(self, observer_type) -> DispatcherObserver   # used by GanttChartCreator
```

- `schedule` is an **attribute** (`self.schedule = Schedule(self.instance)`), not a method.
- `dispatch(operation, machine_id=None)` computes the start time internally (default: `max(machine_next_available_time, job_next_available_time)`); there is **no `start_time` parameter** on `dispatch`. Raises `ValidationError` if the operation isn't ready (verified live: dispatching `jobs[0][1]` first raises) and `UninitializedAttributeError`/`ValidationError` for flexible ops without a machine id.
- Cached query methods (`@_dispatcher_cache`, cache cleared on each dispatch): `unscheduled_operations()`, `available_operations()`, `ongoing_operations()`, `completed_operations()`, `current_time()`, `is_operation_ready(operation)`. (Note: 1.7.1 fixed a bug where these cached methods returned shared mutable lists that callers could corrupt — [issue #90](https://api.github.com/repos/Pabloo22/job_shop_lib/issues/90).)
- Observer pattern: `DispatcherObserver` base class; `HistoryObserver` records every `ScheduledOperation` in `.history` (used for GIFs); `UnscheduledOperationsObserver`, `OptimalOperationsObserver`, and feature observers also exist.
- **Start-time calculators** (from `job_shop_lib.dispatching`, [source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/dispatching/_start_time_calculators.py)): `no_setup_time_calculator` (default), `get_matrix_setup_time_calculator(...)`, `get_machine_dependent_setup_time_calculator(...)`, `get_job_dependent_setup_calculator(...)`, `get_breakdown_calculator(breakdowns: dict[int, list[tuple[int, int]]])` (machine-id → [(start, duration), ...] unavailability windows — the calculator fixed in 1.7.2), `get_arrival_calculator(...)`.

### 5.2 `DispatchingRuleSolver` and rules ([rules package](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/dispatching/rules/__init__.py), verified live)

```python
from job_shop_lib.dispatching.rules import DispatchingRuleSolver, DispatchingRuleType, dispatching_rule_factory

class DispatchingRuleSolver(BaseSolver):
    def __init__(
        self,
        dispatching_rule: str
            | Callable[[Dispatcher], Operation]
            = DispatchingRuleType.MOST_WORK_REMAINING,          # "most_work_remaining" is the default
        machine_chooser: str
            | Callable[[Dispatcher, Operation], int]
            = MachineChooserType.FIRST,
        ready_operations_filter: (
            Iterable[Callable | str | ReadyOperationsFilterType]
            | str | ReadyOperationsFilterType | Callable | None
        ) = (ReadyOperationsFilterType.DOMINATED_OPERATIONS,
             ReadyOperationsFilterType.NON_IMMEDIATE_OPERATIONS),
    )

    def solve(self, instance: JobShopInstance, dispatcher: Dispatcher | None = None) -> Schedule
    def step(self, dispatcher: Dispatcher) -> None
    # BaseSolver.__call__ also works: solver(instance) -> Schedule
```

- `solve` returns a **`Schedule`**; loops `step` until `dispatcher.schedule.is_complete()`. The default ready-operations filter prunes dominated and non-immediate operations (you can pass `ready_operations_filter=None` to disable).
- `dispatching_rule_factory(dispatching_rule: str | DispatchingRuleType) -> Callable[[Dispatcher], Operation]` — case-insensitive (calls `.lower()`); unknown names raise `ValidationError` listing valid options.

**Complete list of built-in rule names** (`DispatchingRuleType`, a `str` Enum — verified live, all six keys):

| Enum member | String value | SPT/MWKR mapping |
|---|---|---|
| `SHORTEST_PROCESSING_TIME` | `"shortest_processing_time"` | **This is SPT** → `shortest_processing_time_rule` |
| `LARGEST_PROCESSING_TIME` | `"largest_processing_time"` | (LPT; not "longest_processing_time") |
| `FIRST_COME_FIRST_SERVED` | `"first_come_first_served"` | FCFS |
| `MOST_WORK_REMAINING` | `"most_work_remaining"` | **This is MWKR** → `most_work_remaining_rule` |
| `MOST_OPERATIONS_REMAINING` | `"most_operations_remaining"` | MOR |
| `RANDOM` | `"random"` | → `random_operation_rule` |

Rule functions (also exported, signature `rule(dispatcher: Dispatcher) -> Operation`): `shortest_processing_time_rule`, `largest_processing_time_rule`, `first_come_first_served_rule`, `most_work_remaining_rule`, `most_operations_remaining_rule`, `random_operation_rule`, plus composable scorers (`score_based_rule`, `score_based_rule_with_tie_breaker`, `observer_based_most_work_remaining_rule`, and score functions `shortest_processing_time_score`, `largest_processing_time_score`, `first_come_first_served_score`, `MostWorkRemainingScorer`, `most_operations_remaining_score`, `random_score`).

**Not present** (checked against the enum/dict): `least_work_remaining`, `number_of_operations_remaining`, `earliest_due_date`, `latest_start_time`, `longest_processing_time`. If you need those, compose via `score_based_rule` with a custom scorer.

**Machine chooser** (`MachineChooserType`): `FIRST` ("first", default) and `RANDOM` ("random") — [source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/dispatching/rules/_machine_chooser_factory.py).

**Ready-operations filters** (`ReadyOperationsFilterType`, in `job_shop_lib.dispatching`): `DOMINATED_OPERATIONS`, `NON_IMMEDIATE_MACHINES`, `NON_IDLE_MACHINES`, `NON_IMMEDIATE_OPERATIONS`, resolved via `ready_operations_filter_factory`, combinable with `create_composite_operation_filter` ([source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/dispatching/_factories.py)).

Reference results (verified live on the installed 1.7.2): ft06 makespans — **SPT = 88**, **MWKR = 61** (optimum = 55), both with the default dominated/non-immediate filters.

### 5.3 Other solvers

- **CP-SAT:** `from job_shop_lib.constraint_programming import ORToolsSolver` — `ORToolsSolver(max_time_in_seconds: float | None = None, log_search_progress: bool = False)`; call as `solver(instance)` (or `solver.solve(instance, arrival_times=None, deadlines=None)`) → returns optimal `Schedule`, raising `NoSolutionFoundError` if the time limit expires. Verified live: ft06 → makespan **55** (the optimum). [source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/constraint_programming/_ortools_solver.py)
- **Simulated annealing** (new in 1.6.0): `from job_shop_lib.metaheuristics import SimulatedAnnealingSolver` — keyword-only `SimulatedAnnealingSolver(*, initial_temperature=25000, ending_temperature=2.5, steps=50000, updates=100, objective_function=None, seed=None, neighbor_generator=swap_in_critical_path)`; importable via `job_shop_lib.metaheuristics` ([source](https://raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/job_shop_lib/metaheuristics/_simulated_annealing_solver.py)).

### 5.4 Validation utilities

There is **no dedicated `job_shop_lib.validation` module**. Feasibility checking is spread across:

1. `Schedule.check_schedule(schedule)` (staticmethod) — machine-id consistency + no overlapping start times per machine; raises `ValidationError`. Runs on `Schedule` construction and on the `schedule` setter.
2. `Dispatcher.dispatch(...)` — raises `ValidationError` for out-of-order (not-ready) operations and machine-id mismatches; `Dispatcher.is_operation_ready(operation)` for manual checks.
3. `Schedule.add(...)` — validates machine-order only (per its docstring it deliberately skips job-precedence checks for performance).
4. `Schedule.critical_path()` and `Schedule.is_complete()` for post-hoc analysis; `Schedule.from_job_sequences(...)` raises `ValidationError` if a sequence can deadlock the dispatcher.
5. `job_shop_lib.exceptions` — `ValidationError`, `UninitializedAttributeError`, `NoSolutionFoundError`.

---

## 6. What changed in 1.7.x (changelog)

From the [GitHub releases API](https://api.github.com/repos/Pabloo22/job_shop_lib/releases) (verified) and live behavior checks:

### 1.7.0 (PyPI 2025-10-01; PRs #78 and #76)
- **New `RewardWithPenalties`** RL reward observer: combines a base reward with penalty functions for deadline/due-date violations; new penalty utilities (`compute_penalty_for_deadlines`, `compute_penalty_for_due_dates`) in `job_shop_lib.metaheuristics`.
- **Modular instance generation:** new `modular_instance_generator(machine_matrix_creator, duration_matrix_creator, *, name_creator, release_dates_matrix_creator, deadlines_matrix_creator, due_dates_matrix_creator, seed)` (a generator function) in `job_shop_lib.generation`; the release notes mark the old `InstanceGenerator`/`GeneralInstanceGenerator` interfaces as deprecated/replaced — though `GeneralInstanceGenerator` still exists and works in 1.7.2 without emitting a deprecation warning (verified live).
- **`load_benchmark_group(group_prefix)`** added to `job_shop_lib.benchmarking`.
- **Renamed `durations_matrix` → `duration_matrix`** (and `durations_matrix_array` → `duration_matrix_array`) on `JobShopInstance`; the old names still work but emit `DeprecationWarning` (verified live).
- `generation` module refactored into `_duration_matrix.py`, `_machine_matrix.py`, `_release_date_matrix.py`, `_size_selectors.py`, `_modular_instance_generator.py`.
- New tutorial notebook `03-Generating-New-Problems.ipynb`.

### 1.7.1 (2026-09-22; fixes #90)
- [Issue #90](https://api.github.com/repos/Pabloo22/job_shop_lib/issues/90): "`Dispatcher` cache returns shared mutable lists; `uncompleted_operations()` corrupts `unscheduled_operations()`" — cached `_dispatcher_cache` methods returned the cached object itself, so callers mutating returned lists corrupted the cache. Fixed in 1.7.1.

### 1.7.2 (2026-10-08; PR #92) — **current latest**
- [PR #92](https://api.github.com/repos/Pabloo22/job_shop_lib/pulls/92): "[BugFix] Handle unsorted breakdown calendars" — `get_breakdown_calculator` could return a start time overlapping a breakdown when the machine's breakdown intervals were not supplied in chronological order (the calculator only walked the list once, in given order). 1.7.2 handles unsorted calendars.

**No breaking API changes in 1.7.1/1.7.2** — both are bugfix patches. The relevant breaking-adjacent change for benchmark hub users is the 1.7.0 `duration_matrix` rename.

---

## 7. Verified code snippets (all executed on `job-shop-lib==1.7.2`, Python 3.12, Windows)

### (a) Load ft06 / a Taillard instance

```python
from job_shop_lib.benchmarking import load_benchmark_instance, load_benchmark_group
from job_shop_lib import JobShopInstance

ft06 = load_benchmark_instance("ft06")
print(ft06.name, ft06.num_jobs, ft06.num_machines, ft06.metadata["optimum"])  # ft06 6 6 55

ta01 = load_benchmark_instance("ta01")            # Taillard 15x15
all_ta = load_benchmark_group("ta")               # list of ta01..ta80

# From a local Taillard-format file:
# instance = JobShopInstance.from_taillard_file("path/to/ta01.txt", name="ta01")
```

Verified output: `ft06 | num_jobs 6 | num_machines 6 | num_operations 36 | metadata optimum 55`; `load_benchmark_group("ta")` → 80 instances.

### (b) Build a schedule with a dispatching rule

```python
from job_shop_lib.benchmarking import load_benchmark_instance
from job_shop_lib.dispatching.rules import DispatchingRuleSolver

ft06 = load_benchmark_instance("ft06")

spt_solver = DispatchingRuleSolver("shortest_processing_time")          # SPT
spt_schedule = spt_solver.solve(ft06)                                  # -> Schedule

mwkr_solver = DispatchingRuleSolver("most_work_remaining")             # MWKR (default rule)
mwkr_schedule = mwkr_solver(ft06)                                      # BaseSolver.__call__

print(spt_schedule.makespan(), mwkr_schedule.makespan())               # 88 61
```

### (c) Render an animated Gantt chart (GIF/MP4)

```python
from job_shop_lib.benchmarking import load_benchmark_instance
from job_shop_lib.dispatching import Dispatcher
from job_shop_lib.dispatching.rules import DispatchingRuleSolver
from job_shop_lib.visualization.gantt import (
    plot_gantt_chart, create_gantt_chart_gif, GanttChartCreator,
)

ft06 = load_benchmark_instance("ft06")

# Static chart (matplotlib Figure + Axes; import from .gantt, NOT job_shop_lib.visualization):
schedule = DispatchingRuleSolver("most_work_remaining").solve(ft06)
fig, ax = plot_gantt_chart(schedule, title="ft06 — MWKR")             # plt.show() to display

# Option 1: one-call animated GIF from a solver (frames rendered internally):
create_gantt_chart_gif(
    instance=ft06,
    gif_path="ft06_mwkr.gif",
    solver=DispatchingRuleSolver("most_work_remaining"),
    fps=4,
)

# Option 2: GanttChartCreator facade (auto-attaches a HistoryObserver to the dispatcher):
dispatcher = Dispatcher(ft06)
creator = GanttChartCreator(dispatcher, gif_config={"gif_path": "ft06_creator.gif", "fps": 4})
DispatchingRuleSolver("most_work_remaining").solve(ft06, dispatcher)  # creator records the history
creator.create_gif()                                                  # no args; uses gif_config
# creator.create_video() works the same way for .mp4 (needs imageio[ffmpeg], bundled by default)
```

### (d) Access the schedule / makespan (and optimal solve with CP-SAT)

```python
from job_shop_lib.benchmarking import load_benchmark_instance
from job_shop_lib.constraint_programming import ORToolsSolver

ft06 = load_benchmark_instance("ft06")

schedule = ORToolsSolver(max_time_in_seconds=30)(ft06)     # optimal solve
print(schedule.makespan())                                 # 55  (= ft06 optimum)

# schedule.schedule: list[list[ScheduledOperation]], one list per machine:
for so in schedule.schedule[0]:                            # machine 0, in execution order
    print(so.operation.job_id, so.machine_id, so.start_time, so.end_time)

print(schedule.is_complete())                              # True
print(schedule.job_sequences())                            # [[job ids per machine], ...]
cp = schedule.critical_path()                              # bottleneck operations
# Dispatching-rule schedule exposes the same API: sched.makespan(), sched.schedule[m]...
```

Verified: CP-SAT ft06 → 55; `schedule.schedule[0][0]` → `S-Op(operation=O(m=0, d=3, j=0, p=1), start_time=6, machine_id=0)`.

---

## 8. Module map (v1.7.2)

From the [repo tree](https://api.github.com/repos/Pabloo22/job_shop_lib/git/trees/main?recursive=1) (v1.7.2 == main):

| Import path | Contents |
|---|---|
| `job_shop_lib` | `JobShopInstance`, `Operation`, `Schedule`, `ScheduledOperation`, `BaseSolver`/`Solver`, `__version__` |
| `job_shop_lib.benchmarking` | `load_benchmark_instance`, `load_all_benchmark_instances`, `load_benchmark_json`, `load_benchmark_group` + bundled 162-instance JSON |
| `job_shop_lib.dispatching` | `Dispatcher`, `DispatcherObserver`, `HistoryObserver`, `UnscheduledOperationsObserver`, `OptimalOperationsObserver`, `DispatcherObserverConfig`, ready-operations filters, start-time calculators |
| `job_shop_lib.dispatching.rules` | `DispatchingRuleSolver`, `DispatchingRuleType`, `dispatching_rule_factory`, `MachineChooserType`, rule functions/scorers |
| `job_shop_lib.dispatching.feature_observers` | `FeatureObserver` family (duration, dates, is_ready, position_in_job, ...) |
| `job_shop_lib.constraint_programming` | `ORToolsSolver` (CP-SAT) |
| `job_shop_lib.metaheuristics` | `SimulatedAnnealingSolver`, neighbor generators, objective/penalty functions |
| `job_shop_lib.visualization.gantt` | matplotlib Gantt charts + GIF/video creation (Section 4) |
| `job_shop_lib.visualization.graphs` | `plot_disjunctive_graph`, `plot_resource_task_graph` |
| `job_shop_lib.graphs` (+ `graph_updaters`) | disjunctive/resource-task graph builders and updaters |
| `job_shop_lib.generation` | `GeneralInstanceGenerator`, `modular_instance_generator`, matrix creators |
| `job_shop_lib.reinforcement_learning` | `SingleJobShopGraphEnv`, `MultiJobShopGraphEnv` (Gymnasium), rewards incl. `RewardWithPenalties` |
| `job_shop_lib.exceptions` | `ValidationError`, `UninitializedAttributeError`, `NoSolutionFoundError` |

Citation the README asks for: the library's arXiv paper is [arXiv:2506.13781](https://arxiv.org/abs/2506.13781).

---

## Sources

- PyPI project page: <https://pypi.org/project/job-shop-lib/>
- PyPI JSON metadata (1.7.2): <https://pypi.org/pypi/job-shop-lib/json>
- PyPI JSON metadata (1.0.0, historical deps): <https://pypi.org/pypi/job-shop-lib/1.0.0/json>
- GitHub repo: <https://github.com/Pabloo22/job_shop_lib>
- GitHub tags API: <https://api.github.com/repos/Pabloo22/job_shop_lib/tags>
- GitHub releases API (changelog): <https://api.github.com/repos/Pabloo22/job_shop_lib/releases>
- Issue #90: <https://github.com/Pabloo22/job_shop_lib/issues/90>
- PR #92: <https://github.com/Pabloo22/job_shop_lib/pulls/92>
- Source files at tag v1.7.2 (raw.githubusercontent.com/Pabloo22/job_shop_lib/v1.7.2/...): `job_shop_lib/__init__.py`, `job_shop_lib/_job_shop_instance.py`, `job_shop_lib/_operation.py`, `job_shop_lib/_schedule.py`, `job_shop_lib/benchmarking/__init__.py`, `job_shop_lib/benchmarking/_load_benchmark.py`, `job_shop_lib/dispatching/__init__.py`, `job_shop_lib/dispatching/_dispatcher.py`, `job_shop_lib/dispatching/_factories.py`, `job_shop_lib/dispatching/_start_time_calculators.py`, `job_shop_lib/dispatching/rules/__init__.py`, `job_shop_lib/dispatching/rules/_dispatching_rule_factory.py`, `job_shop_lib/dispatching/rules/_dispatching_rule_solver.py`, `job_shop_lib/dispatching/rules/_machine_chooser_factory.py`, `job_shop_lib/constraint_programming/_ortools_solver.py`, `job_shop_lib/metaheuristics/_simulated_annealing_solver.py`, `job_shop_lib/visualization/__init__.py`, `job_shop_lib/visualization/gantt/__init__.py`, `job_shop_lib/visualization/gantt/_plot_gantt_chart.py`, `job_shop_lib/visualization/gantt/_gantt_chart_video_and_gif_creation.py`, `job_shop_lib/visualization/gantt/_gantt_chart_creator.py`, `pyproject.toml`, `README.md`, `docs/source/tutorial/02-Solving-the-Problem.ipynb`
- Docs site: <https://job-shop-lib.readthedocs.io/en/latest/>, <https://job-shop-lib.readthedocs.io/en/stable/>
- Repository tree API: <https://api.github.com/repos/Pabloo22/job_shop_lib/git/trees/main?recursive=1>

*(All "verified live" claims were reproduced by installing `job-shop-lib==1.7.2` from PyPI into a clean venv and executing the calls.)*

---

## Actionable summary

- Install: `pip install job-shop-lib==1.7.2` (latest, PyPI 2026-10-08; Python >=3.10,<4.0; MIT). OR-Tools, matplotlib, imageio[ffmpeg], gymnasium, simanneal are all core deps; the ONLY extra is `[pygraphviz]`. No plotly anywhere.
- Core: `from job_shop_lib import JobShopInstance, Operation, Schedule, ScheduledOperation` — `Operation(machines: int|list[int], duration, release_date=0, deadline=None, due_date=None)`; `machine_id` is a property (not a field); identity fields are `job_id`/`position_in_job`/`operation_id`.
- Instance: `JobShopInstance(jobs, name=..., **metadata)`; use `duration_matrix` (the `durations_matrix` name is deprecated since 1.7.0 and warns); properties `num_jobs`, `num_machines`, `num_operations`, `machines_matrix`, `is_flexible`, `total_duration`; `JobShopInstance.from_taillard_file(file_path, encoding="utf-8", comment_symbol="#", name=None, **metadata)` for raw Taillard files.
- Benchmarks: `from job_shop_lib.benchmarking import load_benchmark_instance` — `load_benchmark_instance("ft06")` or "ta01".."ta80"; 162 instances bundled (abz5-9, ft06/10/20, la01-40, orb01-10, swv01-20, yn1-4, ta01-80) with `metadata["optimum"|"lower_bound"|"upper_bound"|"reference"]`; `load_benchmark_group("ta")` (new in 1.7.0).
- Schedule with a rule: `from job_shop_lib.dispatching.rules import DispatchingRuleSolver`; `DispatchingRuleSolver("shortest_processing_time").solve(ft06) -> Schedule`; default rule is `"most_work_remaining"`; default filters prune dominated/non-immediate ops.
- Rules (exactly 6, SPT and MWKR both included): `shortest_processing_time`, `largest_processing_time`, `first_come_first_served`, `most_work_remaining`, `most_operations_remaining`, `random` (enum `DispatchingRuleType`); no LWR/EDD rules built in — use `score_based_rule` with custom scorers.
- Makespan: `schedule.makespan()` is a METHOD (call it, don't index it); also `schedule.is_complete()`, `schedule.job_sequences()`, `schedule.critical_path()`; `schedule.schedule[m]` = per-machine `ScheduledOperation` lists with `.start_time`/`.end_time`.
- Step-by-step control: `from job_shop_lib.dispatching import Dispatcher`; `Dispatcher(instance)`, then `dispatcher.dispatch(operation, machine_id=None)` — start time is computed internally (no `start_time` param); attach `HistoryObserver(dispatcher)` to record dispatch order.
- Gantt (matplotlib, NOT plotly): `from job_shop_lib.visualization.gantt import plot_gantt_chart` — `plot_gantt_chart(schedule, title=None, cmap_name="viridis", ...) -> (Figure, Axes)`; the middle package `job_shop_lib.visualization` has an EMPTY `__init__.py`, so the flat README import fails — always import from `.gantt` (README v1.7.2 is stale; tutorial notebooks are correct).
- Animation: yes, but frame-based (matplotlib PNGs → imageio GIF/MP4), not Plotly frames: `create_gantt_chart_gif(instance, gif_path=None, solver=None, plot_function=None, fps=1, ...)` (pass `solver` XOR `schedule_history`), or `GanttChartCreator(dispatcher, gif_config={"gif_path":..., "fps":4})` then `.create_gif()` (no args; auto-attaches a singleton `HistoryObserver`).
- Optimal solve: `from job_shop_lib.constraint_programming import ORToolsSolver`; `ORToolsSolver(max_time_in_seconds=30)(ft06) -> Schedule` (ft06 → 55). Metaheuristics: `job_shop_lib.metaheuristics.SimulatedAnnealingSolver(*, initial_temperature=25000, steps=50000, ...)` (added 1.6.0).
- 1.7.x changelog: 1.7.0 = `load_benchmark_group`, `modular_instance_generator`, `RewardWithPenalties`, `duration_matrix` rename; 1.7.1 = Dispatcher cache-mutation bugfix (#90); 1.7.2 = `get_breakdown_calculator` unsorted-calendar bugfix (#92). No API breaks in 1.7.1/1.7.2.
- Validation: no dedicated module — `Schedule.check_schedule` (staticmethod, machine-overlap check), `Dispatcher.dispatch` raising `ValidationError` for illegal dispatches, and `Schedule.critical_path()`/`is_complete()` for analysis; exceptions in `job_shop_lib.exceptions`.

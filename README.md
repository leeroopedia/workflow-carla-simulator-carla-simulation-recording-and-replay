# CARLA Simulation Recording and Replay

> Record CARLA driving simulation sessions to binary files and replay them with adjustable speed, camera tracking, and automated event analysis.

## Overview

### What is this?

A Python toolkit for capturing everything that happens in a CARLA driving simulator session — every vehicle movement, pedestrian step, and traffic light change — into a compact binary file. You can then replay that file at any speed, jump to specific moments, follow individual vehicles with the camera, and automatically extract collision and traffic-jam events for analysis.

### Why use this?

Debugging autonomous driving algorithms requires reproducing exact traffic scenarios. Without recording, every test run is ephemeral — if something goes wrong, you have to guess what happened. This workflow gives you deterministic replay of any scenario, plus automated queries that surface the moments that matter (collisions, deadlocks) without watching hours of footage.

### When to use this?

Use this workflow when you need to:

- **Capture a test scenario** for later review or regression testing
- **Replay a crash or near-miss** to understand what happened frame by frame
- **Compare algorithm versions** against the same recorded traffic situation
- **Extract collision statistics** from long simulation runs automatically

**Example use cases:**
- Record 10 minutes of dense urban traffic, then query all vehicle-pedestrian collisions
- Replay a specific 30-second segment at 0.5x speed to debug a lane-change failure
- Run overnight recordings and batch-analyze blocked-vehicle events the next day

---

## Quick Start

### Prerequisites

- **CARLA Simulator** 0.9.14+ running (server mode)
- **Python** 3.10+
- The `carla` Python package (installed via `pip install carla` or built from source)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-carla-simulator-carla-simulation-recording-and-replay.git
cd workflow-carla-simulator-carla-simulation-recording-and-replay
pip install -r requirements.txt
```

### Basic Usage

```bash
# Record a 60-second scenario with traffic
python scripts/record.py --output my_scenario.rec --duration 60

# Inspect the recording metadata
python scripts/inspect.py -f my_scenario.rec

# Replay at 2x speed, following the ego vehicle
python scripts/replay.py -f my_scenario.rec --follow-ego --speed 2.0

# Query all vehicle-pedestrian collisions
python scripts/query_events.py -f my_scenario.rec --collisions --type1 vehicle --type2 walker

# Or run the full pipeline end-to-end
python scripts/run_full_pipeline.py --output my_scenario.rec --duration 60
```

---

## Project Structure

```
workflow-carla-simulator-carla-simulation-recording-and-replay/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Default parameters for all steps
├── src/
│   ├── __init__.py
│   ├── recording/
│   │   ├── __init__.py
│   │   └── recorder.py           # Start/run/stop recording sessions
│   ├── replay/
│   │   ├── __init__.py
│   │   └── replayer.py           # Replay with speed & camera control
│   ├── analysis/
│   │   ├── __init__.py
│   │   ├── inspector.py          # Parse recording metadata
│   │   └── event_query.py        # Query collisions & blocked actors
│   └── utils/
│       ├── __init__.py
│       ├── connection.py          # CARLA server connection helper
│       └── traffic.py             # NPC traffic spawning
├── scripts/
│   ├── record.py                  # Entry point: record a scenario
│   ├── replay.py                  # Entry point: replay a recording
│   ├── inspect.py                 # Entry point: inspect metadata
│   ├── query_events.py            # Entry point: query events
│   └── run_full_pipeline.py       # Entry point: all steps end-to-end
└── tests/
    ├── __init__.py
    ├── test_inspector.py          # Metadata parsing tests
    └── test_event_query.py        # Event query parsing tests
```

**Why this structure?** The workflow has four distinct phases — recording, replay, analysis, and shared utilities — each with different responsibilities. Separating them into `src/` subdirectories keeps the code navigable as you add new query types or recording modes. The `scripts/` directory provides one entry point per task so users can run exactly what they need.

---

## Configuration

All scripts accept command-line arguments. Default values are documented in `config/default.yaml`.

### Key Parameters

| Parameter | Script | Description | Default |
|-----------|--------|-------------|---------|
| `--output` | `record.py` | Recording filename | `recording.rec` |
| `--duration` | `record.py` | Scenario length (seconds) | `30` |
| `--vehicles` | `record.py` | NPC vehicle count | `30` |
| `--walkers` | `record.py` | Pedestrian walker count | `10` |
| `--additional-data` | `record.py` | Record bounding boxes and kinematics | `false` |
| `--speed` | `replay.py` | Playback speed multiplier | `1.0` |
| `--follow-ego` | `replay.py` | Auto-follow the hero vehicle | `false` |
| `--start` | `replay.py` | Start time offset (seconds) | `0.0` |
| `--type1` / `--type2` | `query_events.py` | Actor type filters for collision queries | `any` |
| `--min-time` | `query_events.py` | Seconds stationary to count as "blocked" | `30` |

---

## Detailed Usage

### Step-by-Step Guide

The workflow follows seven steps, matching the [CARLA recorder documentation](https://carla.readthedocs.io/en/latest/adv_recorder/):

#### 1. Start Recording

```bash
python scripts/record.py --output scenario.rec --duration 60 --vehicles 50
```

The recorder captures all actor transforms, traffic light states, and lifecycle events into a `.rec` binary file. The `--additional-data` flag includes bounding boxes and vehicle physics at the cost of larger files.

#### 2–3. Run & Stop Scenario

The `record.py` script handles scenario execution and clean shutdown automatically. Traffic is spawned, the simulation ticks for the specified duration, then traffic is cleaned up and the recording is finalized.

#### 4. Inspect Metadata

```bash
python scripts/inspect.py -f scenario.rec
python scripts/inspect.py -f scenario.rec --show-all        # frame-by-frame detail
python scripts/inspect.py -f scenario.rec --list-actors      # all actor IDs
python scripts/inspect.py -f scenario.rec --save report.txt  # save to file
```

#### 5. Replay

```bash
python scripts/replay.py -f scenario.rec --follow-ego --speed 1.0
python scripts/replay.py -f scenario.rec --follow-id 42 --start 10 --duration 30
python scripts/replay.py -f scenario.rec --no-sync  # fire-and-forget mode
```

#### 6. Adjust Playback Speed

The `--speed` flag sets the initial speed. Values above 2.0 disable actor interpolation, which may cause visual artifacts.

#### 7. Query Events

```bash
# All collisions
python scripts/query_events.py -f scenario.rec --collisions

# Vehicle-pedestrian collisions only
python scripts/query_events.py -f scenario.rec --collisions --type1 vehicle --type2 walker

# Blocked actors (stationary > 20 seconds)
python scripts/query_events.py -f scenario.rec --blocked --min-time 20

# Quick summary
python scripts/query_events.py -f scenario.rec --summary
```

Actor type filters accept both short codes (`v`, `w`, `h`, `t`, `o`, `a`) and readable names (`vehicle`, `walker`, `hero`, `traffic_light`, `other`, `any`).

### Advanced Options

- **Programmatic API**: Import `SimulationRecorder`, `SimulationReplayer`, `RecordingInspector`, and `EventQueryEngine` directly from `src/` for integration into larger pipelines.
- **Context manager**: `SimulationRecorder` supports `with` statements to guarantee clean shutdown.
- **Deterministic replay**: Use `--seed` during recording for reproducible traffic patterns.

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

Tests verify the metadata and event parsing logic using mocked CARLA client responses, so no running server is needed.

---

## References

- [CARLA Recorder Documentation](https://carla.readthedocs.io/en/latest/adv_recorder/)
- [CARLA Recorder Binary File Format](https://carla.readthedocs.io/en/latest/ref_recorder_binary_file_format/)
- [CARLA Simulator GitHub Repository](https://github.com/carla-simulator/carla)
- [CARLA Python API Reference](https://carla.readthedocs.io/en/latest/python_api/)

---

## License

MIT License. See the [CARLA project](https://github.com/carla-simulator/carla) for upstream licensing.

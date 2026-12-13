"""MOZHI prototype application 10.0.0: backend, Google Drive bridge, Kaggle worker and terminal demonstration.

Uses the verified pipeline (mozhi_graph 9.0.0 with the 9.0.1 display) without changing it. No training, no accuracy changes.
"""
__version__ = "10.0.0"


def add_project_paths():
    """Laptop: make the frozen packages importable from the project folders. On Kaggle they are already on the path."""
    import sys
    from pathlib import Path
    scripts = Path(__file__).resolve().parents[2]
    for d in ("step6", "step7", "step8", "step8_1", "step8_2", "step9", "step9_1", "step10"):
        p = str(scripts / d)
        if (scripts / d).is_dir() and p not in sys.path:
            sys.path.insert(0, p)

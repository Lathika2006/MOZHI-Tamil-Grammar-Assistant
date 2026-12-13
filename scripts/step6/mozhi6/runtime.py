"""Runtime detection (Google Colab, Kaggle or local) and the paths used on each platform.

Central storage is always the Google Drive folder MyDrive/MOZHI:
  Colab   through the Drive mount       /content/drive/MyDrive/MOZHI           (LocalStore)
  Kaggle  through the Google Drive API  MyDrive/MOZHI                          (DriveStore)
Training always runs in a fast local work folder; checkpoints and results are copied to central storage and
verified there. The local work folder is temporary on both platforms.
"""

import importlib.util
import os
import shutil
import socket
import time

STORE_SUBDIRS = {
    "code": "code/step6",
    "splits": "data/tamilspell_v1",
    "subsets": "data/subsets/tamilspell_v1",
    "experiments": "experiments/tamilspell_v1",
}


def detect_platform():
    """'kaggle', 'colab' or 'local'. Environment variables are checked first; they are set by each platform."""
    env = os.environ
    if env.get("KAGGLE_KERNEL_RUN_TYPE") or env.get("KAGGLE_URL_BASE") or os.path.isdir("/kaggle/working"):
        return "kaggle"
    if env.get("COLAB_RELEASE_TAG") or env.get("COLAB_GPU") is not None or env.get("COLAB_BACKEND_VERSION"):
        return "colab"
    try:
        if importlib.util.find_spec("google.colab") is not None:
            return "colab"
    except (ImportError, ValueError):
        pass
    return "local"


def pick_work_dir(platform):
    """A local scratch folder with the most free space (Kaggle's /kaggle/working is capped at about 20 GB)."""
    if os.environ.get("MOZHI_WORK"):
        cands = [os.environ["MOZHI_WORK"]]
    elif platform == "kaggle":
        cands = ["/kaggle/tmp/mozhi_work", "/kaggle/working/mozhi_work", "/tmp/mozhi_work"]
    elif platform == "colab":
        cands = ["/content/mozhi_work"]
    else:
        cands = [os.path.join(os.path.expanduser("~"), "mozhi_work")]
    best, best_free = None, -1
    for c in cands:
        try:
            os.makedirs(c, exist_ok=True)
            t = os.path.join(c, ".write_test")
            with open(t, "w") as f:
                f.write("ok")
            os.remove(t)
            free = shutil.disk_usage(c).free
        except OSError:
            continue
        if free > best_free:
            best, best_free = c, free
    if best is None:
        raise RuntimeError(f"no writable work folder among {cands}")
    return best, best_free


def session_id(platform):
    """One id per Python process (stable when the mozhi6 modules are re-imported). Used for experiment leases."""
    key = "MOZHI_SESSION_ID"
    if key not in os.environ:
        os.environ[key] = f"{platform}-{socket.gethostname()[:20]}-{os.getpid()}-{int(time.time())}"
    return os.environ[key]


def gpu_info():
    try:
        import torch
        if not torch.cuda.is_available():
            return {"gpu": None, "gpu_count": 0}
        p = torch.cuda.get_device_properties(0)
        return {"gpu": p.name, "gpu_count": torch.cuda.device_count(), "gpu_memory_gb": round(p.total_memory / 1024**3, 1),
                "compute_capability": f"{p.major}.{p.minor}", "cuda": torch.version.cuda, "torch": torch.__version__}
    except Exception as e:  # noqa: BLE001
        return {"gpu": f"unknown ({type(e).__name__})"}

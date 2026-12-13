"""IndicBERT v2 fine-tuning for 8-label Tamil error classification, with automatic checkpoint resume.

Pipeline: incorrect Tamil sentence -> IndicBERT tokenizer -> pretrained IndicBERT encoder -> linear classification
head -> 8 logits -> sigmoid probabilities -> per-label thresholds -> predicted labels.
Loss: BCEWithLogitsLoss with per-label pos_weight computed on the training subset. No softmax.

Resume: the data order of each epoch is a fixed permutation (seed, epoch), and checkpoints store the next batch
position. After a disconnect, training continues from the exact batch where the last valid checkpoint was taken.
Results are numerically very close but not bit-identical on GPU (some CUDA kernels are non-deterministic).
"""

import dataclasses
import hashlib
import json
import math
import os
import random
import shutil
import time

import numpy as np
import torch

from . import checkpoint as ck
from .data import LABELS, environment_info, normalize_text, pos_weight, read_json, write_json
from .metrics import binarize, compute_metrics, headline, per_label_line, pr_curves, tune_thresholds

DEFAULT_MODEL = "ai4bharat/IndicBERTv2-MLM-only"
DEFAULT_REVISION = "8598f13fe52443bc3fc054fcd665944560145b5c"   # pinned commit, verified 2026-12-09
MODEL_LICENSE = "MIT"


class SimulatedInterruption(RuntimeError):
    """Raised on purpose by the interruption-and-resume test."""


class ResumeForbidden(RuntimeError):
    """An experiment with resume_policy='forbid' (the uninterrupted reference run) has an unfinished checkpoint."""


PATH_FIELDS = ("train_file", "val_dev_file", "tokenizer_path")


@dataclasses.dataclass
class TrainConfig:
    exp_id: str
    train_file: str
    val_dev_file: str
    model_name: str = DEFAULT_MODEL
    revision: str = DEFAULT_REVISION
    tokenizer_path: str = ""          # optional local tokenizer folder (tests only)
    tiny_random_model: bool = False   # tests only: a tiny randomly initialised BERT
    max_length: int = 32
    train_batch_size: int = 64
    eval_batch_size: int = 256
    grad_accum_steps: int = 1
    learning_rate: float = 3e-5
    weight_decay: float = 0.01
    epochs: int = 3
    warmup_ratio: float = 0.06
    max_grad_norm: float = 1.0
    freeze_word_embeddings: bool = False
    pos_weight_cap: float = 10.0
    seed: int = 42
    eval_every_steps: int = 0         # 0 = a quarter of an epoch
    early_stopping_patience: int = 3
    selection_metric: str = "macro_f1"
    mixed_precision: str = "auto"     # auto | fp16 | bf16 | no
    max_steps: int = 0                # 0 = no limit (used only for speed probes)
    # 2 = epoch loop fixed in mozhi6 6.0.1. Part of the config hash, so checkpoints written by the faulty
    # 6.0.0 loop can never be resumed or mistaken for results of the fixed code.
    training_loop_version: int = 2
    # runtime-only settings (do not affect results and are excluded from the config hash)
    ckpt_every_steps: int = 0         # 0 = only time-based, epoch-end, interruption and final checkpoints
    ckpt_every_minutes: float = 15.0
    keep_last: int = 2
    log_every_steps: int = 10
    simulate_interrupt_at_step: int = 0
    allow_cpu: bool = False
    notes: str = ""
    # "auto": resume from the latest valid checkpoint. "forbid": never resume (used by the uninterrupted
    # reference run, whose purpose is to have no interruption); an unfinished checkpoint then raises ResumeForbidden.
    resume_policy: str = "auto"

    RUNTIME_ONLY = ("ckpt_every_steps", "ckpt_every_minutes", "keep_last", "log_every_steps",
                    "simulate_interrupt_at_step", "allow_cpu", "notes", "resume_policy")

    def to_dict(self):
        return dataclasses.asdict(self)

    def config_hash(self):
        """Fingerprint of everything that affects results. Platform-independent since 6.1.0: file paths enter
        only by file name (their contents are verified by SHA-256 when the data are copied in)."""
        return portable_hash(self.to_dict())

    def portable(self):
        return portable_view(self.to_dict())

    @classmethod
    def from_dict(cls, d):
        names = {f.name for f in dataclasses.fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in names})


def portable_view(d):
    """The result-relevant settings with file paths reduced to file names (same value on Colab, Kaggle, local)."""
    out = {k: v for k, v in d.items() if k not in TrainConfig.RUNTIME_ONLY and k != "config_hash"}
    for k in PATH_FIELDS:
        if out.get(k):
            out[k] = os.path.basename(str(out[k]).replace("\\", "/"))
    return out


def portable_hash(d):
    return hashlib.sha256(json.dumps(portable_view(d), sort_keys=True).encode()).hexdigest()[:16]


def legacy_hash(d):
    """mozhi6 6.0.x fingerprint: the same settings but with full file paths (so it differed between platforms)."""
    x = {k: v for k, v in d.items() if k not in TrainConfig.RUNTIME_ONLY and k != "config_hash"}
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:16]


def accepted_hashes(cfg, stored):
    """Config hashes under which existing checkpoints of this experiment may be resumed.
    stored: the experiment's saved config.json (or None). Raises if the stored configuration differs."""
    chash = cfg.config_hash()
    if not stored:
        return {chash}
    if "training_loop_version" not in stored:
        raise RuntimeError("This experiment folder was written by mozhi6 6.0.0, whose epoch loop was faulty. "
                           "Its checkpoints are never reused: archive the folder (section 10.0, after approval).")
    old = stored.get("config_hash")
    if old == chash:
        return {chash}
    if portable_view(stored) == cfg.portable() and old == legacy_hash(stored):
        return {chash, old}                        # same settings; hash written by 6.0.1 with full paths
    diff = sorted(k for k in set(portable_view(stored)) | set(cfg.portable())
                  if portable_view(stored).get(k) != cfg.portable().get(k))
    raise RuntimeError(f"The saved experiment has a different configuration (differs in: {diff}). "
                       "Use a new exp_id instead of mixing runs.")


# --------------------------------------------------------------------------------------------- model + tokenizer
def load_tokenizer(cfg):
    from transformers import AutoTokenizer
    if cfg.tokenizer_path:
        return AutoTokenizer.from_pretrained(cfg.tokenizer_path)
    return AutoTokenizer.from_pretrained(cfg.model_name, revision=cfg.revision)


def build_model(cfg, tok):
    from transformers import AutoModelForSequenceClassification, BertConfig, BertForSequenceClassification
    id2label = {i: l for i, l in enumerate(LABELS)}
    label2id = {l: i for i, l in enumerate(LABELS)}
    torch.manual_seed(cfg.seed)                         # deterministic classification-head initialisation
    if cfg.tiny_random_model:
        conf = BertConfig(vocab_size=len(tok), hidden_size=32, num_hidden_layers=2, num_attention_heads=2,
                          intermediate_size=64, max_position_embeddings=64, num_labels=len(LABELS),
                          problem_type="multi_label_classification", id2label=id2label, label2id=label2id,
                          pad_token_id=tok.pad_token_id)
        model = BertForSequenceClassification(conf)
    else:
        model = AutoModelForSequenceClassification.from_pretrained(
            cfg.model_name, revision=cfg.revision, num_labels=len(LABELS),
            problem_type="multi_label_classification", id2label=id2label, label2id=label2id)
    if cfg.freeze_word_embeddings:
        word_embeddings(model).weight.requires_grad_(False)
    return model


def word_embeddings(model):
    return model.base_model.embeddings.word_embeddings


def embedding_fingerprint(model):
    w = word_embeddings(model).weight.detach().float().cpu().contiguous().numpy()
    return hashlib.sha256(w.tobytes()).hexdigest()[:16]


def param_counts(model):
    tot = sum(p.numel() for p in model.parameters())
    tr = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return {"total": tot, "trainable": tr, "word_embeddings": word_embeddings(model).weight.numel()}


def trainable_state(model, cfg):
    sd = model.state_dict()
    out = {}
    for k, v in sd.items():
        if cfg.freeze_word_embeddings and k.endswith("embeddings.word_embeddings.weight"):
            continue
        out[k] = v.detach().to("cpu").contiguous().clone()
    return out


def load_trainable_state(model, sd, cfg):
    missing, unexpected = model.load_state_dict(sd, strict=False)
    allowed = [m for m in missing if cfg.freeze_word_embeddings and m.endswith("embeddings.word_embeddings.weight")]
    bad = [m for m in missing if m not in allowed]
    if bad or unexpected:
        raise RuntimeError(f"State mismatch. missing={bad} unexpected={unexpected}")


# --------------------------------------------------------------------------------------------- tokenisation
def tokenize(tok, texts, max_length):
    enc = tok([normalize_text(t) for t in texts], add_special_tokens=True, truncation=False)["input_ids"]
    lengths = np.array([len(x) for x in enc])
    ids = [x if len(x) <= max_length else x[: max_length - 1] + [x[-1]] for x in enc]   # keep the final [SEP]
    stats = {"n": int(len(lengths)), "max_tokens": int(lengths.max()) if len(lengths) else 0,
             "mean_tokens": round(float(lengths.mean()), 2) if len(lengths) else 0,
             "p99_tokens": int(np.percentile(lengths, 99)) if len(lengths) else 0,
             "truncated": int((lengths > max_length).sum()), "max_length": max_length}
    return ids, stats


def collate(batch_ids, pad_id, device):
    L = max(len(x) for x in batch_ids)
    ids = torch.full((len(batch_ids), L), pad_id, dtype=torch.long)
    mask = torch.zeros((len(batch_ids), L), dtype=torch.long)
    for i, x in enumerate(batch_ids):
        ids[i, : len(x)] = torch.tensor(x, dtype=torch.long)
        mask[i, : len(x)] = 1
    return ids.to(device, non_blocking=True), mask.to(device, non_blocking=True)


# --------------------------------------------------------------------------------------------- precision
def amp_setup(cfg, device):
    if device.type != "cuda" or cfg.mixed_precision == "no":
        return None, False
    if cfg.mixed_precision == "bf16" or (cfg.mixed_precision == "auto" and torch.cuda.is_bf16_supported()
                                         and torch.cuda.get_device_capability()[0] >= 8):
        return torch.bfloat16, False
    return torch.float16, True


@torch.no_grad()
def predict(model, ids, device, amp_dtype, batch_size, pad_id, y=None, pw=None):
    """Return sigmoid probabilities (n, 8) and, if y is given, the mean weighted BCE loss."""
    model.eval()
    order = np.argsort([len(x) for x in ids], kind="stable")      # length-sorted batches: less padding
    probs = np.zeros((len(ids), len(LABELS)), np.float32)
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pw, reduction="sum") if y is not None else None
    loss_sum = 0.0
    for s in range(0, len(ids), batch_size):
        idx = order[s: s + batch_size]
        x, m = collate([ids[i] for i in idx], pad_id, device)
        with torch.autocast(device_type=device.type, dtype=amp_dtype, enabled=amp_dtype is not None):
            logits = model(input_ids=x, attention_mask=m).logits
        logits = logits.float()
        probs[idx] = torch.sigmoid(logits).cpu().numpy()
        if y is not None:
            loss_sum += float(loss_fn(logits, torch.as_tensor(y[idx], dtype=torch.float32, device=device)))
    loss = loss_sum / (len(ids) * len(LABELS)) if y is not None else None
    return probs, loss


# --------------------------------------------------------------------------------------------- logs
def _append_jsonl(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj) + "\n")


def _truncate_jsonl(path, max_step):
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        keep = [ln for ln in f if ln.strip() and json.loads(ln).get("step", 0) <= max_step]
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.writelines(keep)
    os.replace(path + ".tmp", path)


def read_jsonl(path):
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(ln) for ln in f if ln.strip()]


def _rng_state():
    py = random.getstate()
    npst = np.random.get_state()
    return ({"python": [py[0], list(py[1]), py[2]],
             "numpy": [npst[0], npst[1].tolist(), int(npst[2]), int(npst[3]), float(npst[4])]},
            {"torch": torch.get_rng_state(),
             "cuda": [torch.cuda.get_rng_state(0)] if torch.cuda.is_available() else []})


def _restore_rng(js, pt):
    p = js["python"]
    random.setstate((p[0], tuple(p[1]), p[2]))
    n = js["numpy"]
    np.random.set_state((n[0], np.array(n[1], dtype=np.uint32), n[2], n[3], n[4]))
    torch.set_rng_state(pt["torch"])
    if torch.cuda.is_available() and pt["cuda"]:
        try:
            torch.cuda.set_rng_state(pt["cuda"][0], 0)     # training uses GPU 0 only
        except Exception as e:  # noqa: BLE001
            print(f"  note: CUDA RNG state not restored ({type(e).__name__}); data order is unaffected")
    elif pt["cuda"]:
        print("  note: checkpoint has a CUDA RNG state but no GPU is available here")


def decide_amp(stored, cc_major, bf16_supported, default):
    """Keep the precision an experiment started with, so a run is not switched between fp16 and bf16 when it
    moves to another GPU. stored/default: "float16" | "bfloat16" | "none"."""
    if stored is None or stored == default:
        return default
    if stored == "bfloat16" and not (bf16_supported and cc_major >= 8):
        raise RuntimeError("This experiment started in bf16, which this GPU does not support natively. Resume "
                           "it on a GPU with compute capability >= 8 (e.g. A100/L4), or approve a restart.")
    return stored


# --------------------------------------------------------------------------------------------- training
def run_training(cfg, exp_dir, log=print, sync=None, platform=None):
    """Train, or resume automatically from the latest valid checkpoint. Return the training summary dict.

    sync (optional, see remote.py): after_checkpoint(exp_dir, name, reason) is called after every checkpoint,
    can_delete(name) protects local checkpoints that are not yet verified on central storage, and
    after_summary(exp_dir) is called at the end.
    """
    wall0 = time.time()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type != "cuda" and not (cfg.allow_cpu and cfg.tiny_random_model):
        raise RuntimeError("No GPU detected. IndicBERT training is GPU-only (select a GPU runtime).")
    os.makedirs(exp_dir, exist_ok=True)
    ckpt_dir, logs = os.path.join(exp_dir, "checkpoints"), os.path.join(exp_dir, "logs")
    chash = cfg.config_hash()
    cfg_path = os.path.join(exp_dir, "config.json")
    stored = read_json(cfg_path) if os.path.isfile(cfg_path) else None
    accepted = accepted_hashes(cfg, stored)            # raises if the saved configuration differs
    if stored is None:                                  # written once; never rewritten (keeps the original hash)
        write_json(cfg_path, dict(cfg.to_dict(), config_hash=chash))
    elif len(accepted) > 1:
        log(f"  config saved by mozhi6 6.0.1 (path-dependent hash {stored['config_hash']}); settings identical, "
            f"accepted as {chash}")

    from .data import load_examples
    tr, vd = load_examples(cfg.train_file, "train_subset"), load_examples(cfg.val_dev_file, "val_dev")
    tok = load_tokenizer(cfg)
    tr_ids, tr_tok = tokenize(tok, tr.text, cfg.max_length)
    vd_ids, vd_tok = tokenize(tok, vd.text, cfg.max_length)
    pw_np = pos_weight(tr.y, cfg.pos_weight_cap)
    pw = torch.tensor(pw_np, device=device)
    log(f"[{cfg.exp_id}] train {len(tr)} ({tr.stats()['error_free_rows']} error-free) | val_dev {len(vd)} | "
        f"max tokens train {tr_tok['max_tokens']} val {vd_tok['max_tokens']} | truncated {tr_tok['truncated']}/"
        f"{vd_tok['truncated']}")
    log(f"  pos_weight: " + " ".join(f"{l}={w:.2f}" for l, w in zip(LABELS, pw_np)))

    model = build_model(cfg, tok).to(device)
    emb_fp = embedding_fingerprint(model) if cfg.freeze_word_embeddings else None
    pc = param_counts(model)
    amp_dtype, use_scaler = amp_setup(cfg, device)
    decay, no_decay = [], []
    for n, p in model.named_parameters():
        if p.requires_grad:
            (no_decay if (n.endswith("bias") or "LayerNorm" in n) else decay).append(p)
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": cfg.weight_decay},
                             {"params": no_decay, "weight_decay": 0.0}], lr=cfg.learning_rate, eps=1e-8)
    n, bs, acc = len(tr_ids), cfg.train_batch_size, cfg.grad_accum_steps
    nb = math.ceil(n / bs)
    steps_per_epoch = math.ceil(nb / acc)
    total_steps = steps_per_epoch * cfg.epochs
    if cfg.max_steps:
        total_steps = min(total_steps, cfg.max_steps)
    warm = max(1, int(round(cfg.warmup_ratio * total_steps)))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else max(0.0, (total_steps - s) / max(1, total_steps - warm)))
    eval_every = cfg.eval_every_steps or max(1, steps_per_epoch // 4)
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pw)

    state = {"epoch": 0, "batch_in_epoch": 0, "global_step": 0, "best_metric": -1.0, "best_step": -1,
             "bad_evals": 0, "finished": False, "stop_reason": None, "train_seconds": 0.0, "samples_seen": 0,
             "log_loss_sum": 0.0, "log_loss_n": 0, "eval_loss_sum": 0.0, "eval_loss_n": 0, "resumes": 0,
             "last_eval_step": 0, "amp_dtype": None, "sessions": []}
    log("  checking for checkpoints ...")
    path, meta = ck.find_latest_valid(ckpt_dir, config_hash=accepted, log=log)
    st = read_json(os.path.join(path, "state.json")) if path else None
    if path and cfg.resume_policy == "forbid" and not st.get("finished"):
        raise ResumeForbidden(
            f"{cfg.exp_id} must run without interruption (resume_policy='forbid'), but an unfinished checkpoint "
            f"exists ({os.path.basename(path)}). Resuming would invalidate its purpose. It must be archived and "
            "restarted, which needs approval (section 10.0).")
    # precision: keep the one the experiment started with (fp16 on T4)
    default_amp = {None: "none", torch.float16: "float16", torch.bfloat16: "bfloat16"}[amp_dtype]
    if device.type == "cuda":
        cc = torch.cuda.get_device_capability()[0]
        chosen = decide_amp((st or {}).get("amp_dtype"), cc, torch.cuda.is_bf16_supported(), default_amp)
        if chosen != default_amp:
            log(f"  precision kept from the checkpoint: {chosen} (this GPU's default would be {default_amp})")
        amp_dtype = {"none": None, "float16": torch.float16, "bfloat16": torch.bfloat16}[chosen]
        use_scaler = amp_dtype == torch.float16
    scaler = torch.amp.GradScaler("cuda", enabled=use_scaler) if device.type == "cuda" else None
    if path:
        from safetensors.torch import load_file
        load_trainable_state(model, load_file(os.path.join(path, "model.safetensors")), cfg)
        if cfg.freeze_word_embeddings and meta.get("embedding_fingerprint") != emb_fp:
            raise RuntimeError("Frozen word embeddings differ from the checkpoint's (model revision changed?)")
        opt.load_state_dict(torch.load(os.path.join(path, "optimizer.pt"), map_location=device, weights_only=True))
        sched.load_state_dict(torch.load(os.path.join(path, "scheduler.pt"), weights_only=True))
        if scaler is not None and use_scaler and os.path.isfile(os.path.join(path, "scaler.pt")):
            scaler.load_state_dict(torch.load(os.path.join(path, "scaler.pt"), weights_only=True))
        _restore_rng(st.pop("rng"), torch.load(os.path.join(path, "rng.pt"), weights_only=True))
        state.update(st)
        state["resumes"] += 1
        for fn in ("train_log.jsonl", "eval_log.jsonl"):
            _truncate_jsonl(os.path.join(logs, fn), state["global_step"])
        log(f"  RESUMED {cfg.exp_id} from step {state['global_step']} (epoch {state['epoch']}, next batch "
            f"{state['batch_in_epoch']}/{nb}); best {cfg.selection_metric}={state['best_metric']:.4f} "
            f"at step {state['best_step']}")
        bm = os.path.join(exp_dir, "best", "best_meta.json")
        if state["best_step"] >= 0 and (not os.path.isfile(bm) or read_json(bm).get("step") != state["best_step"]):
            state["best_weights_note"] = (f"best/ does not hold the weights of step {state['best_step']}; they will "
                                          "be replaced at the next improvement")
            log("  WARNING: " + state["best_weights_note"])
    else:
        random.seed(cfg.seed); np.random.seed(cfg.seed); torch.manual_seed(cfg.seed)
        for fn in ("train_log.jsonl", "eval_log.jsonl", "checkpoint_log.jsonl"):
            _truncate_jsonl(os.path.join(logs, fn), 0)      # no leftovers from an attempt without checkpoints
        log("  no valid checkpoint: starting from the pretrained model")
    if state["amp_dtype"] is None:
        state["amp_dtype"] = {None: "none", torch.float16: "float16", torch.bfloat16: "bfloat16"}[amp_dtype]
    if not state["finished"]:
        from .data import environment_info as _env
        e = _env()
        state["sessions"] = list(state.get("sessions") or []) + [{
            "platform": platform or "unknown", "start_step": state["global_step"],
            "started": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()) + " UTC",
            "gpu": e.get("gpu"), "torch": e.get("torch"), "transformers": e.get("transformers"),
            "cuda": e.get("cuda_version") or e.get("cuda"), "precision": state["amp_dtype"]}]
        if len({(s_["gpu"], s_["torch"], s_["transformers"]) for s_ in state["sessions"]}) > 1:
            log("  note: this run spans different GPU/library versions; results are close but not bit-identical")
    if state["finished"]:
        log(f"  training already finished ({state['stop_reason']}). Nothing to do.")
        sp = os.path.join(exp_dir, "results", "training_summary.json")
        return read_json(sp) if os.path.isfile(sp) else {"exp_id": cfg.exp_id, "finished": True}

    best_mem = None                       # best weights not yet published to best/
    ckpt_infos = []
    last_ckpt_time = time.time()
    t_mark = time.time()

    def publish_best():
        nonlocal best_mem
        if best_mem is None:
            return
        from safetensors.torch import save_file
        tmp = os.path.join(exp_dir, "best.tmp")
        if os.path.exists(tmp):
            shutil.rmtree(tmp)
        os.makedirs(tmp)
        save_file(best_mem["sd"], os.path.join(tmp, "model.safetensors"))
        sha, md5 = ck.hash_file(os.path.join(tmp, "model.safetensors"))
        best_mem["meta"]["files"] = {"model.safetensors": {"size": os.path.getsize(os.path.join(tmp, "model.safetensors")),
                                                           "sha256": sha, "md5": md5}}
        write_json(os.path.join(tmp, "best_meta.json"), best_mem["meta"])
        ck.atomic_replace_dir(tmp, os.path.join(exp_dir, "best"))
        best_mem = None

    def save_ckpt(reason):
        nonlocal last_ckpt_time
        publish_best()
        js, pt = _rng_state()
        st = {k: v for k, v in state.items()}
        st["rng"] = js
        from safetensors.torch import save_file
        writers = {
            "model.safetensors": lambda p: save_file(trainable_state(model, cfg), p),
            "optimizer.pt": lambda p: torch.save(opt.state_dict(), p),
            "scheduler.pt": lambda p: torch.save(sched.state_dict(), p),
            "rng.pt": lambda p: torch.save(pt, p),
            "state.json": lambda p: write_json(p, st),
        }
        if scaler is not None and use_scaler:
            writers["scaler.pt"] = lambda p: torch.save(scaler.state_dict(), p)
        _, info = ck.save_checkpoint(ckpt_dir, state["global_step"], writers,
                                     {"config_hash": chash, "exp_id": cfg.exp_id, "reason": reason,
                                      "embedding_fingerprint": emb_fp, "platform": platform},
                                     keep_last=cfg.keep_last, log=log,
                                     can_delete=sync.can_delete if sync is not None else None)
        info.update(step=state["global_step"], reason=reason)
        _append_jsonl(os.path.join(logs, "checkpoint_log.jsonl"), info)
        ckpt_infos.append(info)
        last_ckpt_time = time.time()
        if "size_bytes" in info:
            log(f"  checkpoint step {state['global_step']} ({reason}): {info['size_bytes'] / 1e9:.2f} GB in "
                f"{info['seconds']:.1f}s")
        if sync is not None:
            sync.after_checkpoint(exp_dir, f"step_{state['global_step']:09d}", reason)

    def do_eval():
        nonlocal best_mem
        probs, vloss = predict(model, vd_ids, device, amp_dtype, cfg.eval_batch_size, tok.pad_token_id, vd.y, pw)
        m = compute_metrics(vd.y, binarize(probs, np.full(len(LABELS), 0.5)), probs, vd.example_type)
        tl = state["eval_loss_sum"] / max(1, state["eval_loss_n"])
        state["eval_loss_sum"], state["eval_loss_n"] = 0.0, 0
        rec = {"step": state["global_step"], "epoch": round(state["global_step"] / steps_per_epoch, 4),
               "train_loss": tl, "val_loss": vloss, "lr": sched.get_last_lr()[0],
               **{k: m[k] for k in ("exact_match_accuracy", "micro_f1", "macro_f1", "weighted_f1", "hamming_loss",
                                     "micro_precision", "micro_recall", "macro_precision", "macro_recall")},
               "error_free_false_alarm_rate": m.get("error_free_false_alarm_rate"),
               "per_label_f1": {l: m["per_label"][l]["f1"] for l in LABELS}}
        _append_jsonl(os.path.join(logs, "eval_log.jsonl"), rec)
        state["last_eval_step"] = state["global_step"]
        cur = m[cfg.selection_metric]
        improved = cur > state["best_metric"] + 1e-6
        if improved:
            state["best_metric"], state["best_step"], state["bad_evals"] = cur, state["global_step"], 0
            best_mem = {"sd": trainable_state(model, cfg),
                        "meta": {"step": state["global_step"], "selection_metric": cfg.selection_metric,
                                 "value": cur, "val_dev_metrics_at_0.5": m, "config_hash": chash,
                                 "embedding_fingerprint": emb_fp}}
        else:
            state["bad_evals"] += 1
        model.train()
        log(f"  eval step {state['global_step']} ep {rec['epoch']:.2f}: train_loss {tl:.4f} val_loss {vloss:.4f} "
            f"{headline(m)} {'*best*' if improved else ''}")
        if state["bad_evals"] >= cfg.early_stopping_patience:
            state["finished"], state["stop_reason"] = True, f"early stopping (patience {cfg.early_stopping_patience})"

    model.train()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    if state["global_step"] >= total_steps and not state["finished"]:
        state["finished"], state["stop_reason"] = True, "completed all epochs"
    while state["epoch"] < cfg.epochs and not state["finished"]:
        ep = state["epoch"]
        perm = torch.randperm(n, generator=torch.Generator().manual_seed(cfg.seed * 1000 + ep)).tolist()
        # Leave this loop at the end of every epoch so the next epoch gets its own permutation, and stop
        # after cfg.epochs epochs (6.0.0 kept looping past the epoch end; see reports/phase6).
        while state["epoch"] == ep and state["batch_in_epoch"] < nb and not state["finished"]:
            b0 = state["batch_in_epoch"]
            b1 = min(b0 + acc, nb)
            step_t0 = time.time()
            for mb in range(b0, b1):
                idx = perm[mb * bs:(mb + 1) * bs]
                x, m = collate([tr_ids[i] for i in idx], tok.pad_token_id, device)
                yb = torch.as_tensor(tr.y[idx], dtype=torch.float32, device=device)
                with torch.autocast(device_type=device.type, dtype=amp_dtype, enabled=amp_dtype is not None):
                    logits = model(input_ids=x, attention_mask=m).logits
                loss = loss_fn(logits.float(), yb)
                (scaler.scale(loss / (b1 - b0)) if use_scaler else loss / (b1 - b0)).backward()
                lv = float(loss.detach())
                state["log_loss_sum"] += lv; state["log_loss_n"] += 1
                state["eval_loss_sum"] += lv; state["eval_loss_n"] += 1
                state["samples_seen"] += len(idx)
            if use_scaler:
                scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], cfg.max_grad_norm)
            if use_scaler:
                scaler.step(opt); scaler.update()
            else:
                opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            state["global_step"] += 1
            state["batch_in_epoch"] = b1
            state["train_seconds"] += time.time() - step_t0
            epoch_end = b1 >= nb
            if epoch_end:
                state["epoch"] += 1
                state["batch_in_epoch"] = 0
            gs = state["global_step"]
            if gs % cfg.log_every_steps == 0 or epoch_end:
                if device.type == "cuda":
                    torch.cuda.synchronize()
                el = time.time() - t_mark
                rec = {"step": gs, "epoch": round(gs / steps_per_epoch, 4), "lr": sched.get_last_lr()[0],
                       "loss": state["log_loss_sum"] / max(1, state["log_loss_n"]),
                       "samples_per_s_overall": state["samples_seen"] / max(1e-9, state["train_seconds"]),
                       "wall_seconds_this_session": round(time.time() - wall0, 1)}
                state["log_loss_sum"], state["log_loss_n"] = 0.0, 0
                _append_jsonl(os.path.join(logs, "train_log.jsonl"), rec)
                if gs % (cfg.log_every_steps * 5) == 0 or epoch_end:
                    log(f"  step {gs}/{total_steps} ep {rec['epoch']:.2f} loss {rec['loss']:.4f} lr {rec['lr']:.2e} "
                        f"{rec['samples_per_s_overall']:.0f} samples/s")
                t_mark = time.time()
            if gs % eval_every == 0 or epoch_end:
                if state["last_eval_step"] != gs:
                    do_eval()
            hit_max = bool(cfg.max_steps) and gs >= cfg.max_steps
            if hit_max:
                state["finished"], state["stop_reason"] = True, f"max_steps {cfg.max_steps}"
            elif gs >= total_steps and not state["finished"]:
                state["finished"], state["stop_reason"] = True, "completed all epochs"
            interrupt = bool(cfg.simulate_interrupt_at_step) and gs == cfg.simulate_interrupt_at_step
            if (epoch_end or interrupt or (cfg.ckpt_every_steps and gs % cfg.ckpt_every_steps == 0)
                    or (time.time() - last_ckpt_time) / 60 >= cfg.ckpt_every_minutes) and not state["finished"]:
                save_ckpt("interrupt-test" if interrupt else ("epoch-end" if epoch_end else "periodic"))
            if interrupt:
                raise SimulatedInterruption(
                    f"Simulated interruption at step {gs}. Re-run the same training cell to resume.")
    if not state["finished"]:
        state["finished"], state["stop_reason"] = True, "completed all epochs"
    save_ckpt("final")

    peak = torch.cuda.max_memory_allocated() / 1024**3 if device.type == "cuda" else None
    summary = {
        "exp_id": cfg.exp_id, "config": cfg.to_dict(), "config_hash": chash, "environment": environment_info(),
        "model": {"name": cfg.model_name, "revision": cfg.revision, "license": MODEL_LICENSE,
                  "architecture": type(model).__name__, "params": pc, "amp_dtype": str(amp_dtype)},
        "data": {"train": tr.stats(), "val_dev": vd.stats(), "train_tokens": tr_tok, "val_dev_tokens": vd_tok,
                 "pos_weight": dict(zip(LABELS, pw_np.round(4).tolist()))},
        "schedule": {"steps_per_epoch": steps_per_epoch, "total_steps": total_steps, "warmup_steps": warm,
                     "eval_every_steps": eval_every},
        "result": {"stop_reason": state["stop_reason"], "global_step": state["global_step"],
                   "best_step": state["best_step"], f"best_val_dev_{cfg.selection_metric}": state["best_metric"],
                   "resumes": state["resumes"]},
        "speed": {"train_seconds_total": round(state["train_seconds"], 1),
                  "samples_seen": state["samples_seen"],
                  "train_samples_per_second": round(state["samples_seen"] / max(1e-9, state["train_seconds"]), 1),
                  "peak_gpu_memory_gb_this_session": round(peak, 2) if peak else None,
                  "wall_seconds_this_session": round(time.time() - wall0, 1)},
        "checkpoints_this_session": ckpt_infos,
        "sessions": state.get("sessions", []),
        "precision": state.get("amp_dtype"),
        "best_weights_note": state.get("best_weights_note"),
        "mozhi6_version": _pkg_version(),
    }
    write_json(os.path.join(exp_dir, "results", "training_summary.json"), summary)
    if sync is not None:
        sync.after_summary(exp_dir)
    log(f"[{cfg.exp_id}] finished: {state['stop_reason']}; best val_dev {cfg.selection_metric} "
        f"{state['best_metric']:.4f} at step {state['best_step']}; {summary['speed']['train_samples_per_second']} "
        f"samples/s; peak GPU {summary['speed']['peak_gpu_memory_gb_this_session']} GB")
    return summary


def _pkg_version():
    from . import __version__
    return __version__


# --------------------------------------------------------------------------------------------- evaluation + export
def load_best(exp_dir, device=None):
    cfg = TrainConfig.from_dict(read_json(os.path.join(exp_dir, "config.json")))
    device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tok = load_tokenizer(cfg)
    model = build_model(cfg, tok)
    best = os.path.join(exp_dir, "best")
    if not os.path.isdir(best) and os.path.isdir(best + ".old"):
        best = best + ".old"                                        # interrupted publish: use the previous best
    meta = read_json(os.path.join(best, "best_meta.json"))
    rec = (meta.get("files") or {}).get("model.safetensors")
    if rec and ck.sha256_file(os.path.join(best, "model.safetensors")) != rec["sha256"]:
        raise RuntimeError(f"{best}/model.safetensors does not match its recorded SHA-256 (corrupted copy)")
    from safetensors.torch import load_file
    load_trainable_state(model, load_file(os.path.join(best, "model.safetensors")), cfg)
    if cfg.freeze_word_embeddings and meta.get("embedding_fingerprint") != embedding_fingerprint(model):
        raise RuntimeError("Frozen word embeddings differ from training time")
    return cfg, tok, model.to(device).eval(), meta, device


def score_examples(exp_dir, examples):
    """Sigmoid probabilities of the best model for every example (no training). Returns (probs, info, cfg)."""
    cfg, tok, model, meta, device = load_best(exp_dir)
    amp_dtype, _ = amp_setup(cfg, device)
    ids, tstats = tokenize(tok, examples.text, cfg.max_length)
    t0 = time.time()
    probs, _ = predict(model, ids, device, amp_dtype, cfg.eval_batch_size, tok.pad_token_id)
    secs = time.time() - t0
    del model
    info = {"exp_id": cfg.exp_id, "best_step": meta["step"], "tokens": tstats, "inference_seconds": round(secs, 1),
            "inference_sentences_per_second": round(len(ids) / max(secs, 1e-9), 1)}
    return probs, info, cfg


def evaluate_split(exp_dir, examples, split_name, thresholds=None, tune=False, log=print, suffix=""):
    """Evaluate the best model on a full split. tune=True tunes per-label thresholds on this split (v1 method).
    `suffix` names the result files (e.g. "_v2"), so earlier results are never overwritten."""
    probs, info, cfg = score_examples(exp_dir, examples)
    res = {**info, "split": split_name, "data": examples.stats()}
    res["at_0.5"] = compute_metrics(examples.y, binarize(probs, np.full(len(LABELS), 0.5)), probs,
                                    examples.example_type)
    if tune:
        thr, _ = tune_thresholds(examples.y, probs, kind="prob")
        res["tuned_thresholds"] = dict(zip(LABELS, thr.tolist()))
        thresholds = thr
    if thresholds is not None:
        thr = np.array([thresholds[l] for l in LABELS]) if isinstance(thresholds, dict) else np.asarray(thresholds)
        res["thresholds_used"] = dict(zip(LABELS, thr.tolist()))
        res["at_tuned"] = compute_metrics(examples.y, binarize(probs, thr), probs, examples.example_type)
    res["pr_curves"] = pr_curves(examples.y, probs)
    if thresholds is not None and suffix:
        res["threshold_protocol"] = "thresholds tuned on validation only (see validation_full_metrics_v2.json)"
    out = os.path.join(exp_dir, "results")
    write_json(os.path.join(out, f"{split_name}_metrics{suffix}.json"), res)
    np.savez_compressed(os.path.join(out, f"{split_name}_probs{suffix}.npz"),
                        probs=probs.astype(np.float32 if suffix else np.float16),
                        y=examples.y, example_id=np.array(examples.example_id))
    log(f"[{cfg.exp_id}] {split_name} @0.5   : {headline(res['at_0.5'])}")
    if "at_tuned" in res:
        log(f"[{cfg.exp_id}] {split_name} @tuned : {headline(res['at_tuned'])}")
        log(f"   per-label F1 (tuned): {per_label_line(res['at_tuned'])}")
    return res


def export_model(exp_dir, thresholds, validation_result, log=print, dst_name="export",
                 threshold_source="per-label F1-optimal on the full validation split", extra=None):
    """Write a standalone model (full weights, tokenizer, config, labels, thresholds) to <exp_dir>/<dst_name>/."""
    cfg, tok, model, meta, device = load_best(exp_dir, device=torch.device("cpu"))
    tmp = os.path.join(exp_dir, dst_name + ".tmp")
    if os.path.exists(tmp):
        shutil.rmtree(tmp)
    model.save_pretrained(os.path.join(tmp, "model"), safe_serialization=True)
    tok.save_pretrained(os.path.join(tmp, "model"))
    v = validation_result.get("at_tuned") or validation_result["at_0.5"]
    ef_supported = v.get("error_free_examples", 0) > 0 and "error_free_false_alarm_rate" in v
    write_json(os.path.join(tmp, "mozhi_classifier.json"), {
        "task": "Tamil multi-label grammatical/spelling error classification (MOZHI Phase 6)",
        "labels": LABELS, "id2label": {i: l for i, l in enumerate(LABELS)},
        "thresholds": dict(zip(LABELS, [float(thresholds[l]) for l in LABELS])),
        "threshold_source": threshold_source,
        "max_length": cfg.max_length, "input_normalization": "Unicode NFC; collapse whitespace; strip "
                                                             "(zero-width characters preserved)",
        "base_model": {"name": cfg.model_name, "revision": cfg.revision, "license": MODEL_LICENSE},
        "exp_id": cfg.exp_id, "config_hash": cfg.config_hash(), "best_step": meta["step"],
        "error_free_detection": {
            "supported": bool(ef_supported),
            "validation_false_alarm_rate": v.get("error_free_false_alarm_rate"),
            "note": "Trained with error-free correct sentences from the same split; evaluated on the validation "
                    "split's error-free sentences. Valid only for text similar to the TamilSpell domain."},
        "validation_summary": {k: v[k] for k in ("exact_match_accuracy", "micro_f1", "macro_f1", "weighted_f1",
                                                 "hamming_loss")},
        **(extra or {}),
    })
    dst = os.path.join(exp_dir, dst_name)
    ck.atomic_replace_dir(tmp, dst)
    log(f"[{cfg.exp_id}] exported to {dst} ({ck.dir_size(dst) / 1e9:.2f} GB)")
    return dst


def evaluate_v2(exp_dir, examples, log=print):
    """Threshold protocol v2 on the full validation split (+ its error-free sentences) and export to export_v2/.
    Earlier results (validation_full_metrics.json, export/) are left untouched."""
    from .metrics import save_protocol_results
    probs, info, cfg = score_examples(exp_dir, examples)
    res, thr = save_protocol_results(exp_dir, examples, probs, "prob", info, log=log)
    export_model(exp_dir, res["final_thresholds"], {"at_tuned": res["crossfit_constrained"]}, log=log,
                 dst_name="export_v2", threshold_source=THRESHOLD_SOURCE_V2,
                 extra={"threshold_protocol": res["protocol"], "false_alarm_limit": res["final_tuning"]})
    return res


THRESHOLD_SOURCE_V2 = ("threshold protocol v2: per-label thresholds maximising macro-F1 on the full validation "
                       "split, with error-free false alarms limited to the model's own count at the default "
                       "threshold on the same validation data; validation summary = 2-fold group-disjoint "
                       "cross-fitted estimate")


def inspect_model(cfg, examples_by_name, log=print):
    """Load tokenizer and model once; report parameters and token-length statistics (no training)."""
    tok = load_tokenizer(cfg)
    model = build_model(cfg, tok)
    pc = param_counts(model)
    out = {"model": cfg.model_name, "revision": cfg.revision, "license": MODEL_LICENSE, "params": pc,
           "tokenizer": type(tok).__name__, "vocab_size": len(tok), "tokens": {}}
    for name, ex in examples_by_name.items():
        _, st = tokenize(tok, ex.text, cfg.max_length)
        out["tokens"][name] = st
    log(f"{cfg.model_name}@{cfg.revision[:8]} ({MODEL_LICENSE}): {pc['total'] / 1e6:.1f}M params "
        f"({pc['word_embeddings'] / 1e6:.1f}M word embeddings); trainable {pc['trainable'] / 1e6:.1f}M")
    for name, st in out["tokens"].items():
        log(f"  {name}: max {st['max_tokens']} tokens, p99 {st['p99_tokens']}, mean {st['mean_tokens']}, "
            f"truncated at {st['max_length']}: {st['truncated']}")
    s = examples_by_name[next(iter(examples_by_name))].text[0]
    out["example_tokens"] = tok.convert_ids_to_tokens(tok(normalize_text(s))["input_ids"])
    # This tokenizer's decode() keeps the WordPiece "##" continuation marks, so they are removed before comparing.
    out["example_roundtrip_ok"] = tok.decode(tok(normalize_text(s))["input_ids"], skip_special_tokens=True).replace(
        " ", "").replace("##", "") == normalize_text(s).replace(" ", "")
    log(f"  example: {s} -> {out['example_tokens']} (round-trip ok: {out['example_roundtrip_ok']})")
    del model
    return out

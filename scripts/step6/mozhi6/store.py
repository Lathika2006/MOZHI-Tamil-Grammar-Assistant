"""Central storage for MOZHI Phase 6: one folder tree (MyDrive/MOZHI) used by every runtime.

Two back-ends with the same interface. Paths are relative to the MOZHI folder and use "/".
  LocalStore  a local folder. On Colab this is the Google Drive mount (/content/drive/MyDrive/MOZHI).
  DriveStore  Google Drive through the Drive API v3 (Kaggle). It uses OAuth user credentials taken from a secret
              at run time; nothing is written to disk or printed.

Every transfer is verified before it counts as done:
  upload    remote size and MD5 must equal the local file's (Drive computes the MD5 itself);
  download  written to "<file>.part", checked against the remote size and MD5, then renamed.
Transient network or API errors (timeouts, connection resets, HTTP 429/5xx, rate limits) are retried with
exponential backoff; a transfer that still fails raises TransferError and leaves nothing half-published.

Folder publishing is atomic from a reader's point of view: files are uploaded into "<name>.tmp", the marker file
(e.g. COMPLETE.json) goes last, and only then is the folder renamed to its final name.

Deleting (trash) on Google Drive moves items to the Drive trash (kept 30 days, counts toward quota).
"""

import hashlib
import io
import json
import os
import shutil
import time

FOLDER_MIME = "application/vnd.google-apps.folder"


class StoreError(RuntimeError):
    """A problem with the storage layout (e.g. two Drive items with the same name)."""


class TransferError(RuntimeError):
    """An upload or download failed verification or kept failing after retries."""


def md5_file(path):
    m = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""):
            m.update(b)
    return m.hexdigest()


def _parts(rel):
    return [p for p in str(rel).replace("\\", "/").split("/") if p]


def _join(*parts):
    return "/".join(p for part in parts for p in _parts(part))


class Entry:
    __slots__ = ("name", "is_dir", "size", "md5", "id", "created")

    def __init__(self, name, is_dir, size=None, md5=None, id=None, created=None):
        self.name, self.is_dir, self.size, self.md5, self.id, self.created = name, is_dir, size, md5, id, created

    def __repr__(self):
        return f"Entry({self.name!r}, dir={self.is_dir}, size={self.size})"


# ================================================================================================= base class
class Store:
    kind = "base"

    # --- interface implemented by the back-ends
    def describe(self): raise NotImplementedError
    def stat(self, rel): raise NotImplementedError                    # Entry or None
    def listdir(self, rel): raise NotImplementedError                 # [Entry]; [] if missing
    def makedirs(self, rel): raise NotImplementedError
    def read_bytes(self, rel): raise NotImplementedError              # bytes or None
    def write_bytes(self, rel, data): raise NotImplementedError
    def download(self, rel, local_path): raise NotImplementedError   # verified
    def upload(self, local_path, rel, skip_if_same=True): raise NotImplementedError   # "uploaded" | "unchanged"
    def rename(self, rel, new_name): raise NotImplementedError        # same folder; refuses to overwrite
    def move(self, rel, new_parent_rel, new_name=None): raise NotImplementedError
    def trash(self, rel): raise NotImplementedError
    def md5(self, rel): raise NotImplementedError

    # --- shared helpers
    def exists(self, rel):
        return self.stat(rel) is not None

    def isdir(self, rel):
        e = self.stat(rel)
        return bool(e and e.is_dir)

    def read_json(self, rel):
        b = self.read_bytes(rel)
        if b is None:
            return None
        try:
            return json.loads(b.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None

    def write_json(self, rel, obj):
        self.write_bytes(rel, json.dumps(obj, indent=1, ensure_ascii=False).encode("utf-8"))

    def walk_files(self, rel):
        """All files below rel as (relative-to-rel path, Entry)."""
        out = []
        for e in self.listdir(rel):
            if e.is_dir:
                out += [(_join(e.name, p), x) for p, x in self.walk_files(_join(rel, e.name))]
            else:
                out.append((e.name, e))
        return out

    def upload_tree(self, local_dir, rel, last=(), skip_if_same=True):
        """Upload every file under local_dir to rel (verified). Files named in `last` are uploaded at the end."""
        files = []
        for dp, _, fs in os.walk(local_dir):
            for f in fs:
                if f.endswith(".part"):
                    continue
                files.append(os.path.relpath(os.path.join(dp, f), local_dir).replace("\\", "/"))
        files.sort(key=lambda p: (os.path.basename(p) in last, p))
        self.makedirs(rel)
        stats = {"uploaded": 0, "unchanged": 0, "bytes": 0}
        for p in files:
            r = self.upload(os.path.join(local_dir, p), _join(rel, p), skip_if_same=skip_if_same)
            stats[r] += 1
            if r == "uploaded":
                stats["bytes"] += os.path.getsize(os.path.join(local_dir, p))
        return stats

    def download_tree(self, rel, local_dir):
        n = 0
        for p, e in self.walk_files(rel):
            self.download(_join(rel, p), os.path.join(local_dir, *p.split("/")))
            n += 1
        return n

    def publish_dir(self, local_dir, rel, last=(), keep_prev=False):
        """Atomically replace folder `rel` with the contents of local_dir.
        Upload to rel.tmp (marker files last), then rel -> rel.prev, rel.tmp -> rel, then trash rel.prev
        (unless keep_prev: the caller trashes it once a dependent upload has succeeded)."""
        parts = _parts(rel)
        name, parent = parts[-1], _join(*parts[:-1])
        tmp, prev = rel + ".tmp", rel + ".prev"
        if self.exists(tmp):
            self.trash(tmp)
        st = self.upload_tree(local_dir, tmp, last=last, skip_if_same=False)
        if self.exists(rel):
            if self.exists(prev):
                self.trash(prev)
            self.rename(rel, name + ".prev")
        self.rename(tmp, name)
        if not keep_prev and self.exists(prev):
            self.trash(prev)
        return st


# ================================================================================================= local folder
class LocalStore(Store):
    """A local folder, e.g. the Google Drive mount on Colab. Deleting there moves items to the Drive trash."""
    kind = "local"

    def __init__(self, root, label=None):
        self.root = os.path.abspath(root)
        self.label = label or self.root

    def _p(self, rel):
        return os.path.join(self.root, *_parts(rel))

    def describe(self):
        return f"{self.label}"

    def stat(self, rel):
        p = self._p(rel)
        if not os.path.exists(p):
            return None
        d = os.path.isdir(p)
        return Entry(os.path.basename(p), d, None if d else os.path.getsize(p))

    def listdir(self, rel):
        p = self._p(rel)
        if not os.path.isdir(p):
            return []
        out = []
        for n in sorted(os.listdir(p)):
            q = os.path.join(p, n)
            d = os.path.isdir(q)
            out.append(Entry(n, d, None if d else os.path.getsize(q)))
        return out

    def md5(self, rel):
        p = self._p(rel)
        return md5_file(p) if os.path.isfile(p) else None

    def makedirs(self, rel):
        os.makedirs(self._p(rel), exist_ok=True)

    def read_bytes(self, rel):
        p = self._p(rel)
        if not os.path.isfile(p):
            return None
        with open(p, "rb") as f:
            return f.read()

    def write_bytes(self, rel, data):
        p = self._p(rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".part", "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(p + ".part", p)
        if self.read_bytes(rel) != data:
            raise TransferError(f"read-back mismatch after writing {rel}")

    def download(self, rel, local_path):
        src = self._p(rel)
        if not os.path.isfile(src):
            raise TransferError(f"{rel} does not exist in {self.describe()}")
        os.makedirs(os.path.dirname(os.path.abspath(local_path)), exist_ok=True)
        part = local_path + ".part"
        shutil.copyfile(src, part)
        if os.path.getsize(part) != os.path.getsize(src) or md5_file(part) != md5_file(src):
            os.remove(part)
            raise TransferError(f"verification failed while copying {rel}")
        os.replace(part, local_path)

    def upload(self, local_path, rel, skip_if_same=True):
        dst = self._p(rel)
        size, m = os.path.getsize(local_path), md5_file(local_path)
        if skip_if_same and os.path.isfile(dst) and os.path.getsize(dst) == size and md5_file(dst) == m:
            return "unchanged"
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(local_path, dst + ".part")
        with open(dst + ".part", "rb+") as f:
            os.fsync(f.fileno())
        os.replace(dst + ".part", dst)
        if os.path.getsize(dst) != size or md5_file(dst) != m:
            raise TransferError(f"verification failed after copying to {rel}")
        return "uploaded"

    def rename(self, rel, new_name):
        src = self._p(rel)
        dst = os.path.join(os.path.dirname(src), new_name)
        if os.path.exists(dst):
            raise StoreError(f"cannot rename {rel}: {new_name} already exists")
        os.rename(src, dst)

    def move(self, rel, new_parent_rel, new_name=None):
        src = self._p(rel)
        dst_dir = self._p(new_parent_rel)
        os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, new_name or os.path.basename(src))
        if os.path.exists(dst):
            raise StoreError(f"cannot move {rel}: {dst} already exists")
        shutil.move(src, dst)

    def trash(self, rel):
        p = self._p(rel)
        if os.path.isdir(p):
            shutil.rmtree(p)
        elif os.path.exists(p):
            os.remove(p)


# ================================================================================================= Google Drive API
def _is_transient(e):
    if isinstance(e, (ConnectionError, TimeoutError)):
        return True
    name = type(e).__name__
    if name in ("HttpError", "ResumableUploadError"):
        status = getattr(getattr(e, "resp", None), "status", None)
        try:
            status = int(status)
        except (TypeError, ValueError):
            status = None
        if status in (408, 429, 500, 502, 503, 504):
            return True
        if status == 403 and any(r in str(e) for r in ("rateLimitExceeded", "userRateLimitExceeded",
                                                       "backendError", "sharingRateLimitExceeded")):
            return True
        return False
    # socket, ssl and httplib2 errors (imported lazily to keep this module dependency-free)
    if isinstance(e, (FileNotFoundError, PermissionError, IsADirectoryError, NotADirectoryError, FileExistsError)):
        return False                                   # local file problems: retrying cannot help
    if isinstance(e, OSError):
        return True
    mod = type(e).__module__ or ""
    return mod.startswith(("httplib2", "ssl", "socket", "http.client", "urllib3", "requests"))


class DriveStore(Store):
    """Google Drive (My Drive) through the Drive API v3. root: the folder name under My Drive (default MOZHI).

    The `_api_*` methods are the only places that talk to Google; the tests replace them with an in-memory fake.
    """
    kind = "gdrive"
    FIELDS = "id,name,mimeType,size,md5Checksum,createdTime,parents"

    def __init__(self, service=None, root="MOZHI", log=print, retries=6, chunk_mb=32, backoff=1.0,
                 sleep=time.sleep, create_root=False):
        self.svc = service
        self.root_name = root
        self.log = log
        self.retries = retries
        self.chunk = chunk_mb * 1024 * 1024
        self.backoff = backoff
        self.sleep = sleep
        self._cache = {}
        rid = self._api_root_id()
        items = [f for f in self._call(self._api_list, rid, root) if f["mimeType"] == FOLDER_MIME]
        if len(items) > 1:
            raise StoreError(f"My Drive has {len(items)} folders named {root!r}; keep exactly one")
        if not items:
            if not create_root:
                raise StoreError(f"My Drive has no folder named {root!r}. Check that the token belongs to the "
                                 f"Google account that holds MyDrive/{root}.")
            items = [self._call(self._api_create_folder, rid, root)]
        self._cache[""] = items[0]["id"]

    @classmethod
    def from_token_info(cls, token_info, root="MOZHI", log=print, **kw):
        """token_info: dict with client_id, client_secret, refresh_token (from drive_auth_local.py)."""
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        creds = Credentials.from_authorized_user_info(token_info, scopes=["https://www.googleapis.com/auth/drive"])
        creds.refresh(Request())                       # fails early and clearly if the token was revoked/expired
        svc = build("drive", "v3", credentials=creds, cache_discovery=False)
        return cls(svc, root=root, log=log, **kw)

    # ---------------------------------------------------------------- low-level API (the only Google calls)
    def _api_root_id(self):
        return "root"

    def _api_list(self, parent_id, name=None):
        q = f"'{parent_id}' in parents and trashed = false"
        if name is not None:
            q += " and name = '" + name.replace("\\", "\\\\").replace("'", "\\'") + "'"
        out, token = [], None
        while True:
            r = self.svc.files().list(q=q, spaces="drive", pageSize=1000, pageToken=token,
                                      fields=f"nextPageToken, files({self.FIELDS})").execute()
            out += r.get("files", [])
            token = r.get("nextPageToken")
            if not token:
                return out

    def _api_get(self, file_id):
        return self.svc.files().get(fileId=file_id, fields=self.FIELDS).execute()

    def _api_create_folder(self, parent_id, name):
        return self.svc.files().create(body={"name": name, "mimeType": FOLDER_MIME, "parents": [parent_id]},
                                       fields=self.FIELDS).execute()

    def _api_upload(self, local_path, parent_id, name, file_id=None):
        from googleapiclient.http import MediaFileUpload
        size = os.path.getsize(local_path)
        resumable = size > 5 * 1024 * 1024
        media = MediaFileUpload(local_path, mimetype="application/octet-stream", resumable=resumable,
                                chunksize=self.chunk if resumable else -1)
        files = self.svc.files()
        req = (files.update(fileId=file_id, media_body=media, fields=self.FIELDS) if file_id else
               files.create(body={"name": name, "parents": [parent_id]}, media_body=media, fields=self.FIELDS))
        if not resumable:
            return req.execute(num_retries=self.retries)
        resp = None
        while resp is None:
            _, resp = req.next_chunk(num_retries=self.retries)
        return resp

    def _api_download(self, file_id, fh):
        from googleapiclient.http import MediaIoBaseDownload
        dl = MediaIoBaseDownload(fh, self.svc.files().get_media(fileId=file_id), chunksize=self.chunk)
        done = False
        while not done:
            _, done = dl.next_chunk(num_retries=self.retries)

    def _api_update(self, file_id, body=None, add_parents=None, remove_parents=None):
        kw = {"fileId": file_id, "body": body or {}, "fields": self.FIELDS}
        if add_parents:
            kw["addParents"] = add_parents
        if remove_parents:
            kw["removeParents"] = remove_parents
        return self.svc.files().update(**kw).execute()

    # ---------------------------------------------------------------- retry wrapper
    def _call(self, fn, *a, **kw):
        delay = self.backoff
        for attempt in range(self.retries + 1):
            try:
                return fn(*a, **kw)
            except Exception as e:  # noqa: BLE001
                if attempt >= self.retries or not _is_transient(e):
                    raise
                self.log(f"    Drive: {type(e).__name__} ({str(e)[:120]}); retry {attempt + 1}/{self.retries} "
                         f"in {delay:.0f}s")
                self.sleep(delay)
                delay = min(delay * 2, 60)

    # ---------------------------------------------------------------- path resolution
    def _children(self, parent_id, name):
        return self._call(self._api_list, parent_id, name)

    def _one(self, parent_id, name, where):
        items = self._children(parent_id, name)
        if len(items) > 1:
            raise StoreError(f"Google Drive has {len(items)} items named {name!r} in {where or 'MOZHI'}: "
                             "remove the duplicates by hand (keep the newest complete one)")
        return items[0] if items else None

    def _folder_id(self, rel, create=False):
        parts = _parts(rel)
        key = ""
        fid = self._cache[""]
        for p in parts:
            nkey = _join(key, p)
            if nkey in self._cache:
                fid = self._cache[nkey]
                key = nkey
                continue
            item = self._one(fid, p, key)
            if item is None:
                if not create:
                    return None
                item = self._call(self._api_create_folder, fid, p)
                same = [x for x in self._children(fid, p) if x["mimeType"] == FOLDER_MIME]
                if len(same) > 1:       # a retried create made a duplicate: keep the oldest, trash empty extras
                    same.sort(key=lambda x: x.get("createdTime", ""))
                    for extra in same[1:]:
                        if not self._call(self._api_list, extra["id"]):
                            self._call(self._api_update, extra["id"], body={"trashed": True})
                    item = same[0]
            elif item["mimeType"] != FOLDER_MIME:
                raise StoreError(f"{nkey} is a file, expected a folder")
            fid = item["id"]
            self._cache[nkey] = fid
            key = nkey
        return fid

    def _forget(self, rel):
        rel = _join(rel)
        for k in list(self._cache):
            if k and (k == rel or k.startswith(rel + "/")):
                del self._cache[k]

    def _item(self, rel):
        parts = _parts(rel)
        if not parts:
            return {"id": self._cache[""], "name": self.root_name, "mimeType": FOLDER_MIME}
        pid = self._folder_id(_join(*parts[:-1]))
        if pid is None:
            return None
        return self._one(pid, parts[-1], _join(*parts[:-1]))

    @staticmethod
    def _entry(f):
        d = f["mimeType"] == FOLDER_MIME
        return Entry(f["name"], d, None if d else int(f.get("size", 0)), f.get("md5Checksum"), f["id"],
                     f.get("createdTime"))

    # ---------------------------------------------------------------- interface
    def describe(self):
        return f"Google Drive (API): MyDrive/{self.root_name}"

    def stat(self, rel):
        f = self._item(rel)
        return self._entry(f) if f else None

    def listdir(self, rel):
        fid = self._folder_id(rel)
        if fid is None:
            return []
        return sorted((self._entry(f) for f in self._call(self._api_list, fid)), key=lambda e: e.name)

    def md5(self, rel):
        e = self.stat(rel)
        return e.md5 if e and not e.is_dir else None

    def makedirs(self, rel):
        self._folder_id(rel, create=True)

    def read_bytes(self, rel):
        e = self.stat(rel)
        if e is None or e.is_dir:
            return None
        for attempt in range(3):
            bio = io.BytesIO()
            try:
                self._call(self._api_download, e.id, bio)
            except Exception as ex:  # noqa: BLE001
                if attempt == 2 or not _is_transient(ex):
                    raise
                continue
            data = bio.getvalue()
            if len(data) == e.size and (e.md5 is None or hashlib.md5(data).hexdigest() == e.md5):
                return data
        raise TransferError(f"download of {rel} failed verification 3 times")

    def write_bytes(self, rel, data):
        import tempfile
        fd, tmp = tempfile.mkstemp(prefix="mozhi_", suffix=".bin")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            self.upload(tmp, rel, skip_if_same=True)
        finally:
            os.remove(tmp)

    def download(self, rel, local_path):
        e = self.stat(rel)
        if e is None or e.is_dir:
            raise TransferError(f"{rel} does not exist on {self.describe()}")
        os.makedirs(os.path.dirname(os.path.abspath(local_path)), exist_ok=True)
        part = local_path + ".part"
        last = None
        for attempt in range(3):
            try:
                with open(part, "wb") as fh:
                    self._call(self._api_download, e.id, fh)
                if os.path.getsize(part) == e.size and (e.md5 is None or md5_file(part) == e.md5):
                    os.replace(part, local_path)
                    return
                last = "size/MD5 mismatch"
            except Exception as ex:  # noqa: BLE001
                if not _is_transient(ex):
                    if os.path.exists(part):
                        os.remove(part)
                    raise
                last = f"{type(ex).__name__}: {ex}"
            if os.path.exists(part):
                os.remove(part)
            self.log(f"    Drive: download of {rel} failed ({last}); attempt {attempt + 2}/3")
            self.sleep(self.backoff * (attempt + 1))
        raise TransferError(f"download of {rel} failed 3 times ({last})")

    def upload(self, local_path, rel, skip_if_same=True):
        parts = _parts(rel)
        parent_rel, name = _join(*parts[:-1]), parts[-1]
        pid = self._folder_id(parent_rel, create=True)
        size, m = os.path.getsize(local_path), md5_file(local_path)
        existing = self._one(pid, name, parent_rel)
        if existing is not None and existing["mimeType"] == FOLDER_MIME:
            raise StoreError(f"{rel} is a folder, cannot upload a file there")
        if skip_if_same and existing is not None and existing.get("md5Checksum") == m \
                and int(existing.get("size", -1)) == size:
            return "unchanged"
        last = None
        for attempt in range(3):
            try:
                resp = self._call(self._api_upload, local_path, pid, name, existing["id"] if existing else None)
            except Exception as ex:  # noqa: BLE001
                if not _is_transient(ex):
                    raise
                resp, last = None, f"{type(ex).__name__}: {ex}"
            if resp is not None:
                if resp.get("md5Checksum") == m and int(resp.get("size", -1)) == size:
                    if existing is None:      # remove duplicates left by a create that was retried
                        for x in self._children(pid, name):
                            if x["id"] != resp["id"]:
                                self._call(self._api_update, x["id"], body={"trashed": True})
                    return "uploaded"
                last = "remote size/MD5 differ from the local file"
                if existing is None:
                    self._call(self._api_update, resp["id"], body={"trashed": True})
            existing = self._one(pid, name, parent_rel)
            self.log(f"    Drive: upload of {rel} failed ({last}); attempt {attempt + 2}/3")
            self.sleep(self.backoff * (attempt + 1))
        raise TransferError(f"upload of {rel} failed 3 times ({last})")

    def rename(self, rel, new_name):
        f = self._item(rel)
        if f is None:
            raise StoreError(f"cannot rename {rel}: not found")
        parts = _parts(rel)
        pid = self._folder_id(_join(*parts[:-1]))
        if self._children(pid, new_name):
            raise StoreError(f"cannot rename {rel}: {new_name} already exists")
        self._call(self._api_update, f["id"], body={"name": new_name})
        self._forget(rel)

    def move(self, rel, new_parent_rel, new_name=None):
        f = self._item(rel)
        if f is None:
            raise StoreError(f"cannot move {rel}: not found")
        old_pid = self._folder_id(_join(*_parts(rel)[:-1]))
        new_pid = self._folder_id(new_parent_rel, create=True)
        name = new_name or f["name"]
        if self._children(new_pid, name):
            raise StoreError(f"cannot move {rel}: {new_parent_rel}/{name} already exists")
        self._call(self._api_update, f["id"], body={"name": name}, add_parents=new_pid, remove_parents=old_pid)
        self._forget(rel)

    def trash(self, rel):
        f = self._item(rel)
        if f is None:
            return
        self._call(self._api_update, f["id"], body={"trashed": True})
        self._forget(rel)

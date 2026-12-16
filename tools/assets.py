"""Binary assets (textures, models, sounds) live in S3, not in git.

git keeps only `assets.lock.json`: for every asset path, its sha256, size and modification time. The bytes are stored
content-addressed in the bucket (`blobs/sha256/<ab>/<sha256>`), so any commit can get back exactly the files it
names, and a file that was tampered with or truncated is refused (the hash is checked after every download).

    python tools/assets.py status            # what is missing / changed / new (read only)
    python tools/assets.py pull              # download what is missing or different (no credentials needed)
    python tools/assets.py pull --only "Art/feSteamEngine/**"
    python tools/assets.py push              # upload new/changed files and update assets.lock.json (credentials)
    python tools/assets.py push --dry-run
    python tools/assets.py site              # publish site/public/models/*.glb at site/models/<name>.glb
    python tools/assets.py verify            # every blob of the lock exists in the bucket (HEAD, no download)

Configuration: tools/assets.json (what is an asset, public URL, bucket). Credentials, only for `push` and `site`:
the git-ignored `credentials-s3-ForgedInAshes.json` at the repo root ({"url", "accessKey", "secretKey"}) or the
environment variables FIA_S3_ACCESS_KEY / FIA_S3_SECRET_KEY (and optionally FIA_S3_ENDPOINT). Uploads need boto3
(`pip install boto3`); `pull`, `status` and `verify` use only the standard library.
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(REPO, "tools", "assets.json"), encoding="utf-8"))
LOCK = os.path.join(REPO, CFG["lock_file"])
CACHE = os.path.join(REPO, "tools", "out", "assets_hash_cache.json")
ROOTS = sorted({p.split("/")[0] if p.startswith("Art/") else os.path.dirname(p) for p in CFG["include"]})
CTYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".glb": "model/gltf-binary",
          ".wav": "audio/wav", ".ogg": "audio/ogg", ".json": "application/json"}


# ------------------------------------------------------------------------------------------------ paths and globs
def glob_re(pattern):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r"\Z", re.IGNORECASE)


INCLUDE = [glob_re(p) for p in CFG["include"]]
EXCLUDE = [glob_re(p) for p in CFG["exclude"]]


def is_asset(rel):
    return any(r.match(rel) for r in INCLUDE) and not any(r.match(rel) for r in EXCLUDE)


EXCLUDE_DIRS = [glob_re(p[:-3]) for p in CFG["exclude"] if p.endswith("/**")]


def excluded_dir(rel):
    return any(r.match(rel) for r in EXCLUDE_DIRS)


def scan():
    """Every asset file on disk, as repo-relative paths with forward slashes."""
    found = []
    for root in ROOTS:
        top = os.path.join(REPO, root)
        for d, dirs, files in os.walk(top):
            rd = os.path.relpath(d, REPO).replace(os.sep, "/")
            dirs[:] = [x for x in dirs if not excluded_dir(rd + "/" + x)]
            for f in files:
                rel = rd + "/" + f
                if is_asset(rel):
                    found.append(rel)
    return sorted(found)


def abspath(rel):
    return os.path.join(REPO, *rel.split("/"))


# ------------------------------------------------------------------------------------------------ hashing (cached)
def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Hasher:
    def __init__(self):
        self.cache = load_json(CACHE, {})
        self.dirty = False

    def info(self, rel):
        st = os.stat(abspath(rel))
        key = [st.st_size, st.st_mtime_ns]
        c = self.cache.get(rel)
        if c and c[:2] == key:
            return {"sha256": c[2], "size": st.st_size, "mtime": int(st.st_mtime)}
        sha = sha256_file(abspath(rel))
        self.cache[rel] = key + [sha]
        self.dirty = True
        return {"sha256": sha, "size": st.st_size, "mtime": int(st.st_mtime)}

    def infos(self, rels):
        with cf.ThreadPoolExecutor(8) as ex:
            return dict(zip(rels, ex.map(self.info, rels)))

    def save(self):
        if self.dirty:
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            with open(CACHE, "w", encoding="utf-8") as f:
                json.dump(self.cache, f)


def read_lock():
    return load_json(LOCK, {"version": 1, "files": {}})


def write_lock(lock):
    lock["files"] = dict(sorted(lock["files"].items()))
    with open(LOCK, "w", encoding="utf-8", newline="\n") as f:
        json.dump(lock, f, indent=1, sort_keys=False)
        f.write("\n")


def blob_key(sha):
    return "%s/%s/%s" % (CFG["blob_prefix"], sha[:2], sha)


def public_url(key):
    return "%s/%s/%s" % (CFG["public_url"].rstrip("/"), CFG["bucket"], key)


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%.1f %s" % (n, unit)) if unit != "B" else ("%d B" % n)
        n /= 1024.0


def matches_only(rel, only):
    return not only or any(glob_re(o).match(rel) for o in only)


# ------------------------------------------------------------------------------------------------ status
def diff(only=None):
    lock = read_lock()["files"]
    h = Hasher()
    disk = [r for r in scan() if matches_only(r, only)]
    infos = h.infos(disk)
    h.save()
    missing = sorted(r for r in lock if matches_only(r, only) and r not in infos)
    changed = sorted(r for r in disk if r in lock and lock[r]["sha256"] != infos[r]["sha256"])
    new = sorted(r for r in disk if r not in lock)
    return lock, infos, missing, changed, new


def cmd_status(a):
    lock, infos, missing, changed, new = diff(a.only)
    print("[assets] %d in assets.lock.json, %d on disk" % (len(lock), len(infos)))
    for title, rows in (("missing on disk (pull)", missing), ("changed on disk (push)", changed),
                        ("new, not in the lock (push)", new)):
        if rows:
            print("  %s: %d" % (title, len(rows)))
            for r in rows[: a.limit]:
                print("    " + r)
            if len(rows) > a.limit:
                print("    ... and %d more" % (len(rows) - a.limit))
    if not (missing or changed or new):
        print("  everything up to date")
    return 0


# ------------------------------------------------------------------------------------------------ pull
def download(rel, entry, retries=3):
    url = public_url(blob_key(entry["sha256"]))
    dest = abspath(rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    last = None
    for attempt in range(retries):
        fd, tmp = tempfile.mkstemp(prefix=".assets-", dir=os.path.dirname(dest))
        try:
            h = hashlib.sha256()
            req = urllib.request.Request(url, headers={"User-Agent": "ForgedInAshes-assets/1"})
            with urllib.request.urlopen(req, timeout=60) as r, os.fdopen(fd, "wb") as out:
                for chunk in iter(lambda: r.read(1 << 20), b""):
                    h.update(chunk)
                    out.write(chunk)
            if h.hexdigest() != entry["sha256"]:
                raise IOError("sha256 mismatch for %s (got %s)" % (rel, h.hexdigest()[:12]))
            os.replace(tmp, dest)
            if entry.get("mtime"):
                os.utime(dest, (entry["mtime"], entry["mtime"]))
            return entry["size"]
        except (OSError, urllib.error.URLError) as e:
            last = e
            if os.path.exists(tmp):
                os.remove(tmp)
            time.sleep(1 + attempt * 2)
    raise IOError("%s: %s" % (rel, last))


def cmd_pull(a):
    lock, infos, missing, changed, new = diff(a.only)
    todo = missing + (changed if a.force else [])
    if changed and not a.force:
        print("[assets] %d file(s) differ from the lock and were KEPT (local edits?). --force overwrites them:"
              % len(changed))
        for r in changed[:10]:
            print("    " + r)
    if not todo:
        print("[assets] nothing to download")
        return 0
    total = sum(lock[r]["size"] for r in todo)
    print("[assets] downloading %d file(s), %s from %s" % (len(todo), human(total), CFG["public_url"]))
    done, failed, t0 = 0, [], time.time()
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(download, r, lock[r]): r for r in todo}
        for i, f in enumerate(cf.as_completed(futs), 1):
            try:
                done += f.result()
            except Exception as e:  # noqa: BLE001 - report every failure, keep going
                failed.append(str(e))
            if i % 50 == 0 or i == len(todo):
                print("  %d/%d  %s  %.0fs" % (i, len(todo), human(done), time.time() - t0), flush=True)
    for e in failed:
        print("  FAILED " + e)
    # the freshly written files get their lock mtime, so the hash cache must see them again
    h = Hasher()
    h.infos([r for r in todo if os.path.exists(abspath(r))])
    h.save()
    return 1 if failed else 0


# ------------------------------------------------------------------------------------------------ push / site
def s3_client(optional=False):
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        sys.exit("[assets] push needs boto3: pip install boto3")
    cred = load_json(os.path.join(REPO, CFG["credentials_file"]), {})
    access = os.environ.get("FIA_S3_ACCESS_KEY") or cred.get("accessKey")
    secret = os.environ.get("FIA_S3_SECRET_KEY") or cred.get("secretKey")
    if not (access and secret):
        if optional:
            return None
        sys.exit("[assets] no credentials: create %s or set FIA_S3_ACCESS_KEY / FIA_S3_SECRET_KEY"
                 % CFG["credentials_file"])
    cfg = Config(signature_version="s3v4", s3={"addressing_style": "path"}, connect_timeout=5,
                 retries={"max_attempts": 4, "mode": "standard"})
    # the credentials file may name a LAN/loopback endpoint (the server's own view); fall back to the public one
    candidates = [os.environ.get("FIA_S3_ENDPOINT"), cred.get("url"), CFG["public_url"]]
    for ep in [c for c in candidates if c]:
        s3 = boto3.client("s3", endpoint_url=ep, aws_access_key_id=access, aws_secret_access_key=secret,
                          region_name="us-east-1", config=cfg)
        try:
            s3.head_bucket(Bucket=CFG["bucket"])
            print("[assets] S3 endpoint " + ep)
            return s3
        except Exception as e:  # noqa: BLE001
            print("[assets] endpoint %s unavailable (%s)" % (ep, type(e).__name__))
    sys.exit("[assets] no S3 endpoint reachable")


def remote_blobs(s3):
    have = set()
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=CFG["bucket"], Prefix=CFG["blob_prefix"] + "/"):
        for o in page.get("Contents", []):
            have.add(o["Key"].rsplit("/", 1)[-1])
    return have


def transfer_config():
    from boto3.s3.transfer import TransferConfig
    # Cloudflare in front of the bucket refuses request bodies over 100 MB: keep parts well below that
    return TransferConfig(multipart_threshold=48 << 20, multipart_chunksize=48 << 20, max_concurrency=4)


def put(s3, rel, key, cache_control):
    ext = os.path.splitext(rel)[1].lower()
    s3.upload_file(abspath(rel), CFG["bucket"], key, Config=transfer_config(), ExtraArgs={
        "ContentType": CTYPES.get(ext, "application/octet-stream"), "CacheControl": cache_control})


def cmd_push(a):
    lock_doc = read_lock()
    lock, infos, missing, changed, new = diff(a.only)
    todo = changed + new
    # the bucket is public read-only: listing what it already has needs the credentials (also in a dry run)
    s3 = s3_client(optional=a.dry_run)
    have = remote_blobs(s3) if s3 else set()
    if s3 is None:
        print("[assets] no credentials: the dry run cannot tell which blobs the bucket already has")
    upload = sorted({infos[r]["sha256"]: r for r in sorted(infos) if infos[r]["sha256"] not in have}.items())
    size = sum(infos[r]["size"] for _, r in upload)
    print("[assets] %d changed, %d new; %d blob(s) to upload (%s)%s" % (
        len(changed), len(new), len(upload), human(size), " [dry run]" if a.dry_run else ""))
    if a.dry_run:
        for r in todo[: a.limit]:
            print("    " + r)
        return 0
    failed, bad_sha, done, t0 = [], set(), 0, time.time()
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(put, s3, r, blob_key(sha), "public, max-age=31536000, immutable"): r for sha, r in upload}
        for i, f in enumerate(cf.as_completed(futs), 1):
            r = futs[f]
            try:
                f.result()
                done += infos[r]["size"]
            except Exception as e:  # noqa: BLE001
                failed.append("%s: %s" % (r, e))
                bad_sha.add(infos[r]["sha256"])
            if i % 50 == 0 or i == len(upload):
                print("  %d/%d  %s  %.0fs" % (i, len(upload), human(done), time.time() - t0), flush=True)
    for r in todo:
        if infos[r]["sha256"] not in bad_sha:
            lock_doc["files"][r] = infos[r]
    if a.prune:
        for r in missing:
            del lock_doc["files"][r]
        print("[assets] removed %d entr(ies) whose file is gone" % len(missing))
    write_lock(lock_doc)
    for e in failed:
        print("  FAILED " + e)
    print("[assets] assets.lock.json updated: commit it")
    if not a.no_site:
        cmd_site(a, s3)
    return 1 if failed else 0


def cmd_site(a, s3=None):
    """The website loads GLB models from a stable URL: <public_url>/<bucket>/site/models/<name>.glb."""
    s3 = s3 or s3_client()
    lock = read_lock()["files"]
    prefix = CFG["site_models_prefix"]
    remote = {}
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=CFG["bucket"], Prefix=prefix + "/"):
        for o in page.get("Contents", []):
            remote[o["Key"]] = o["ETag"].strip('"')
    todo = []
    for rel in sorted(r for r in lock if r.startswith("site/public/models/")):
        key = prefix + "/" + rel.rsplit("/", 1)[-1]
        if not os.path.exists(abspath(rel)):
            continue
        # single-part uploads have ETag = md5: skip what is already identical
        md5 = hashlib.md5(open(abspath(rel), "rb").read()).hexdigest()
        if remote.get(key) != md5:
            todo.append((rel, key))
    print("[assets] site models: %d to publish under %s" % (len(todo), public_url(prefix + "/")))
    with cf.ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda t: put(s3, t[0], t[1], "public, max-age=600"), todo))
    return 0


# ------------------------------------------------------------------------------------------------ verify
def head(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "ForgedInAshes-assets/1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, int(r.headers.get("Content-Length") or -1)
    except urllib.error.HTTPError as e:
        return e.code, -1


def cmd_verify(a):
    lock = read_lock()["files"]
    blobs = {}
    for r, e in lock.items():
        if matches_only(r, a.only):
            blobs.setdefault(e["sha256"], (r, e["size"]))
    bad = []
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for (sha, (r, size)), (code, length) in zip(blobs.items(),
                                                     ex.map(lambda s: head(public_url(blob_key(s))), blobs)):
            if code != 200 or length != size:
                bad.append("%s  HTTP %s  size %s/%s" % (r, code, length, size))
    print("[assets] %d blob(s) checked, %d problem(s)" % (len(blobs), len(bad)))
    for b in bad[: a.limit]:
        print("    " + b)
    return 1 if bad else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["status", "pull", "push", "site", "verify"])
    p.add_argument("--only", action="append", help="glob of repo paths (repeatable), e.g. 'Art/feCrusher/**'")
    p.add_argument("--jobs", type=int, default=8)
    p.add_argument("--limit", type=int, default=25, help="rows listed per group")
    p.add_argument("--force", action="store_true", help="pull: overwrite local files that differ from the lock")
    p.add_argument("--dry-run", action="store_true", help="push: show what would be uploaded")
    p.add_argument("--prune", action="store_true", help="push: drop lock entries whose file was deleted")
    p.add_argument("--no-site", action="store_true", help="push: do not publish the site models")
    a = p.parse_args()
    if a.command == "site":
        return cmd_site(a)
    return {"status": cmd_status, "pull": cmd_pull, "push": cmd_push, "verify": cmd_verify}[a.command](a)


if __name__ == "__main__":
    sys.exit(main())

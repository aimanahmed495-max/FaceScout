"""Scope-controlled collector.

Only hosts on the analyst-approved allowlist are fetched. Pages are crawled to a small
depth to enumerate image links (e.g. a directory listing discovered by a dork, whose
individual photos were never returned by the search itself). Every fetch is logged.
"""
import datetime as dt
import os
import re
import time
import urllib.error
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, unquote

import cv2
import numpy as np

from .hashing import sha256_bytes

IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")
UA = "FaceScout-edu/0.1 (class project; approved-scope only)"
MAX_BYTES = 20 * 1024 * 1024


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "img" and a.get("src"):
            self.links.append(a["src"])


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _fetch(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("response too large")
        return data, r.headers.get("Content-Type", "")


def _log_source(db, case_id, url, depth, status, detail=""):
    db.execute(
        "INSERT INTO sources(case_id,url,depth,status,detail,fetched_at) VALUES(?,?,?,?,?,?)",
        (case_id, url, depth, status, detail, _now()),
    )
    db.commit()


def _robots_ok(url, cache):
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in cache:
        rp = urllib.robotparser.RobotFileParser()
        try:
            data, _ = _fetch(base + "/robots.txt", timeout=5)
            rp.parse(data.decode("utf-8", "ignore").splitlines())
        except Exception:
            rp = None  # no robots.txt available -> nothing to obey
        cache[base] = rp
    rp = cache[base]
    return True if rp is None else rp.can_fetch(UA, url)


def collect(db, case_id, seeds, allowed_hosts, out_dir, max_depth=2, delay=0.1, log=print):
    """Crawl approved seeds, download images, hash, dedupe, record provenance.

    Returns dict of counters. allowed_hosts is a set of 'host:port' / 'host' strings.
    """
    os.makedirs(out_dir, exist_ok=True)
    stats = {"pages_ok": 0, "pages_failed": 0, "blocked": 0, "images_new": 0,
             "images_duplicate": 0, "not_image": 0}
    allowed = {h.lower() for h in allowed_hosts}
    robots_cache, seen_pages, seen_imgs = {}, set(), set()
    queue = [(u, 0, None) for u in seeds]

    def host_ok(u):
        p = urlparse(u)
        return p.netloc.lower() in allowed or p.hostname and p.hostname.lower() in allowed

    while queue:
        url, depth, parent = queue.pop(0)
        if url in seen_pages:
            continue
        seen_pages.add(url)
        if not host_ok(url):
            _log_source(db, case_id, url, depth, "blocked_host", "not on approved allowlist")
            stats["blocked"] += 1
            log(f"[blocked] {url}")
            continue
        if not _robots_ok(url, robots_cache):
            _log_source(db, case_id, url, depth, "blocked_robots", "disallowed by robots.txt")
            stats["blocked"] += 1
            continue
        try:
            time.sleep(delay)
            data, ctype = _fetch(url)
        except (urllib.error.URLError, ValueError, TimeoutError, OSError) as e:
            _log_source(db, case_id, url, depth, "error", str(e))
            stats["pages_failed"] += 1
            log(f"[error] {url}: {e}")
            continue
        _log_source(db, case_id, url, depth, "ok", ctype)
        stats["pages_ok"] += 1
        log(f"[ok] {url}")

        parser = _Links()
        parser.feed(data.decode("utf-8", "ignore"))
        for href in parser.links:
            link = urljoin(url, href).split("#")[0]
            path = urlparse(link).path.lower()
            if path.endswith(IMG_EXT):
                if link in seen_imgs:
                    continue
                seen_imgs.add(link)
                _grab_image(db, case_id, link, url, out_dir, host_ok, stats, delay, log)
            elif depth < max_depth and re.search(r"(/|\.html?)$", urlparse(link).path or "/"):
                queue.append((link, depth + 1, url))
    return stats


def _grab_image(db, case_id, link, page_url, out_dir, host_ok, stats, delay, log):
    if not host_ok(link):
        _log_source(db, case_id, link, -1, "blocked_host", "image host not approved")
        stats["blocked"] += 1
        log(f"[blocked] {link}")
        return
    try:
        time.sleep(delay)
        data, _ = _fetch(link)
    except (urllib.error.URLError, ValueError, TimeoutError, OSError) as e:
        _log_source(db, case_id, link, -1, "error", str(e))
        stats["pages_failed"] += 1
        log(f"[error] {link}: {e}")
        return
    if cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) is None:
        _log_source(db, case_id, link, -1, "not_image", "failed to decode")
        stats["not_image"] += 1
        return
    sha = sha256_bytes(data)
    now = _now()
    if db.execute("SELECT 1 FROM assets WHERE sha256=?", (sha,)).fetchone():
        db.execute("INSERT INTO duplicates(sha256,source_url,page_url,collected_at) VALUES(?,?,?,?)",
                   (sha, link, page_url, now))
        db.commit()
        stats["images_duplicate"] += 1
        log(f"[dup] {link}")
        return
    fname = os.path.basename(unquote(urlparse(link).path))
    path = os.path.join(out_dir, f"{sha[:12]}_{fname}")
    with open(path, "wb") as f:
        f.write(data)
    db.execute(
        "INSERT INTO assets(case_id,sha256,source_url,page_url,filename,path,bytes,collected_at) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (case_id, sha, link, page_url, fname, path, len(data), now))
    db.commit()
    stats["images_new"] += 1
    log(f"[new] {link} sha256={sha[:12]}")

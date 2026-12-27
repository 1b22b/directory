#!/usr/bin/env python3
"""Batch-import listing photos from a folder, matching file names to listing slugs.

    python3 tools/import_photos.py --dry-run
    python3 tools/import_photos.py
    python3 tools/import_photos.py --push

Reads the top-level image files in the source folder (default
/home/brian/Desktop/DPhotos). A file named <slug>.jpg becomes that listing's
primary photo (1200x800 WebP plus a 528x368 WebP thumbnail). A file named
<slug>-2.jpg, <slug>-3.jpg, and so on becomes an extra gallery photo, unless
<slug>-2 is itself a listing slug (an exact slug match always wins).

Each photo is converted with the same code as tools/add_photo.py. The site is
rebuilt and tested once, after the whole batch. Processed originals are moved
to <source>/processed/ unless --keep is given.

Python 3.6+.
"""
from __future__ import print_function

import argparse
import datetime
import difflib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

DEFAULT_SOURCE = "/home/brian/Desktop/DPhotos"
FALLBACK_REPO = "/home/brian/Downloads/directory"
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp", ".heic")
SUFFIX_RE = re.compile(r"^(.*)-(\d+)$")


def die(msg):
    sys.stderr.write(msg.rstrip() + "\n")
    sys.exit(1)


def default_repo():
    here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(here)
    if os.path.isfile(os.path.join(parent, "data", "sample-data.json")) and \
            os.path.isfile(os.path.join(parent, "tools", "add_photo.py")):
        return parent
    return FALLBACK_REPO


def load_add_photo(repo):
    path = os.path.join(repo, "tools", "add_photo.py")
    if not os.path.isfile(path):
        die("tools/add_photo.py not found in %s" % repo)
    spec = importlib.util.spec_from_file_location("add_photo", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # Make sure the helpers write into the chosen repo.
    mod.ROOT = repo
    mod.DATA = os.path.join(repo, "data", "sample-data.json")
    return mod


def run(cmd, cwd):
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = proc.communicate()
    text = (out + err).decode("utf-8", "replace")
    return proc.returncode, text


def git(repo, args):
    return run(["git"] + args, repo)


def list_images(source):
    names = []
    for name in sorted(os.listdir(source)):
        if name.startswith("."):
            continue
        path = os.path.join(source, name)
        if not os.path.isfile(path):
            continue
        ext = os.path.splitext(name)[1].lower()
        if ext in IMAGE_EXTS:
            names.append(name)
    return names


def normalize_stem(name):
    stem = os.path.splitext(name)[0]
    # A name copied from a URL may carry path pieces or a trailing .html.
    stem = stem.replace("\\", "/")
    if "/" in stem:
        stem = stem.rsplit("/", 1)[-1]
    changed = True
    while changed:
        changed = False
        low = stem.lower()
        for tail in (".html", ".htm"):
            if low.endswith(tail):
                stem = stem[:-len(tail)]
                changed = True
                break
    return stem


def relaxed(text):
    return re.sub(r"\s+", "-", text.strip().lower())


class Matcher(object):
    def __init__(self, slugs):
        self.slugs = set(slugs)
        self.slug_list = sorted(self.slugs)
        self.relaxed_map = {}
        for slug in self.slug_list:
            self.relaxed_map.setdefault(relaxed(slug), []).append(slug)

    def exact_or_relaxed(self, stem):
        """Return (slug, note) or (None, note)."""
        if stem in self.slugs:
            return stem, ""
        key = relaxed(stem)
        hits = self.relaxed_map.get(key, [])
        if len(hits) == 1:
            return hits[0], "matched after ignoring case/spaces"
        if len(hits) > 1:
            return None, "ambiguous"
        return None, ""

    def match(self, stem):
        """Return dict with slug, append, number, note; or None with suggestions."""
        slug, note = self.exact_or_relaxed(stem)
        if slug:
            return {"slug": slug, "append": False, "number": 0, "note": note}
        m = SUFFIX_RE.match(stem.strip())
        if m and int(m.group(2)) >= 2:
            prefix = m.group(1)
            slug, note = self.exact_or_relaxed(prefix)
            if slug:
                return {"slug": slug, "append": True, "number": int(m.group(2)), "note": note}
        sugg = difflib.get_close_matches(relaxed(stem), self.slug_list, n=3, cutoff=0.6)
        if m:
            for s in difflib.get_close_matches(relaxed(m.group(1)), self.slug_list, n=3, cutoff=0.6):
                if s not in sugg:
                    sugg.append(s)
        return {"suggestions": sugg[:3]}


def existing_photos(ap, listing):
    return [x for x in (listing.get("photos") or []) if x and not ap.is_placeholder(x)]


def next_gallery_name(repo, slug, photos):
    n = 2
    while True:
        rel = "images/listings/%s-%d.webp" % (slug, n)
        if not os.path.exists(os.path.join(repo, rel)) and rel not in photos:
            return rel
        n += 1


OUTPUT_PREFIXES = ("images/listings/", "data/", "listing/", "reports/", "about-the-data/",
                   "closed/", "giles/", "pulaski/", "montgomery/", "floyd/", "radford/",
                   "tazewell/", "bland/", "mercer-wv/", "monroe-wv/", "summers-wv/")
OUTPUT_FILES = ("index.html", "sitemap.xml", "robots.txt", "js/nrv-map.js")


def is_import_output(rel):
    return rel in OUTPUT_FILES or rel.startswith(OUTPUT_PREFIXES)


def file_digest(path):
    import hashlib
    if not os.path.isfile(path):
        return None
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def snapshot(repo, rel):
    return file_digest(os.path.join(repo, rel))


def dirty_snapshot(repo):
    """Map each path with uncommitted changes to its current content digest."""
    code, text = git(repo, ["status", "--porcelain", "-z", "--untracked-files=all"])
    result = {}
    if code != 0:
        return result
    entries = [e for e in text.split("\0") if e]
    skip_next = False
    for entry in entries:
        if skip_next:
            skip_next = False
            continue
        status = entry[:2]
        rel = entry[3:]
        if "R" in status or "C" in status:
            skip_next = True
        result[rel] = snapshot(repo, rel)
    return result


def unique_dest(folder, name):
    dest = os.path.join(folder, name)
    if not os.path.exists(dest):
        return dest
    stem, ext = os.path.splitext(name)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(folder, "%s-%s%s" % (stem, stamp, ext))
    n = 2
    while os.path.exists(dest):
        dest = os.path.join(folder, "%s-%s-%d%s" % (stem, stamp, n, ext))
        n += 1
    return dest


def process_one(ap, repo, src, item, date):
    """Apply one photo using add_photo.py's helpers. Returns list of written repo paths."""
    data = ap.load_data()
    listing = None
    for cand in data.get("listings", []):
        if cand.get("slug") == item["slug"]:
            listing = cand
            break
    if listing is None:
        raise RuntimeError("listing %s disappeared" % item["slug"])
    slug = item["slug"]
    written = []
    photos = existing_photos(ap, listing)

    if item["append"] and photos:
        extra_rel = next_gallery_name(repo, slug, photos)
        extra_abs = os.path.join(repo, extra_rel)
        tool = ap.resize_to(src, extra_abs, ap.FULL_SIZE)
        photos.append(extra_rel)
        listing["photos"] = photos
        ap.save_data(data)
        written.append(extra_rel)
        print("  appended gallery photo %s (1200x800) using %s (%d photos total)" % (extra_rel, tool, len(photos)))
        return written

    if item["append"]:
        print("  note: %s has no custom photo yet, so this file becomes its primary photo" % slug)

    full_rel = "images/listings/%s.webp" % slug
    thumb_rel = "images/listings/%s-thumb.webp" % slug
    old = ap.current_full(listing)
    if old and not ap.is_placeholder(old):
        old_abs = os.path.join(repo, old)
        if os.path.isfile(old_abs):
            archive_dir = os.path.join(repo, "images", "listings", "archive")
            if not os.path.isdir(archive_dir):
                os.makedirs(archive_dir)
            dest = ap.archive_name(slug, date, archive_dir)
            shutil.copy2(old_abs, dest)
            archived = os.path.relpath(dest, repo).replace(os.sep, "/")
            history = listing.get("photo_history")
            if not isinstance(history, list):
                history = []
            history.append({"src": archived, "date": date})
            listing["photo_history"] = history
            written.append(archived)
            print("  archived previous photo to %s" % archived)
        if len(photos) > 1:
            print("  note: %s had %d gallery photos; the new primary photo resets the gallery to this one" % (slug, len(photos)))

    tool = ap.resize_to(src, os.path.join(repo, full_rel), ap.FULL_SIZE)
    ap.resize_to(src, os.path.join(repo, thumb_rel), ap.THUMB_SIZE)
    listing["photos"] = [full_rel]
    listing["photo"] = thumb_rel
    ap.save_data(data)
    written.extend([full_rel, thumb_rel])
    print("  wrote %s (1200x800) and %s (528x368) using %s" % (full_rel, thumb_rel, tool))
    return written


def main():
    parser = argparse.ArgumentParser(description="Batch-import listing photos named after listing slugs.")
    parser.add_argument("source_pos", nargs="?", metavar="source", help="Folder of photos (default: %s)" % DEFAULT_SOURCE)
    parser.add_argument("--source", dest="source_opt", help="Folder of photos (same as the positional source)")
    parser.add_argument("--repo", help="Directory repo (default: the repo this script lives in)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen without changing anything")
    parser.add_argument("--push", action="store_true", help="Commit the imported photos and push to origin main")
    parser.add_argument("--keep", action="store_true", help="Leave processed originals in the source folder")
    parser.add_argument("--no-build", action="store_true", help="Skip build_pages.py and test_zip.js")
    parser.add_argument("--date", help="Date recorded for archived photos, YYYY-MM-DD (default: today)")
    args = parser.parse_args()

    if args.source_pos and args.source_opt and os.path.abspath(args.source_pos) != os.path.abspath(args.source_opt):
        die("Give the source folder once, either as the positional source or with --source.")
    source = os.path.abspath(os.path.expanduser(args.source_opt or args.source_pos or DEFAULT_SOURCE))
    repo = os.path.abspath(os.path.expanduser(args.repo or default_repo()))
    if args.push and args.no_build:
        die("--push needs the rebuild and tests; do not combine it with --no-build.")
    if args.push and args.dry_run:
        die("--push does nothing in a --dry-run; drop one of them.")
    date = args.date or datetime.date.today().isoformat()
    try:
        datetime.datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        die("--date must be YYYY-MM-DD")

    if not os.path.isdir(source):
        die("Source folder not found: %s" % source)
    if not os.path.isfile(os.path.join(repo, "data", "sample-data.json")):
        die("Not a directory repo (no data/sample-data.json): %s" % repo)

    ap = load_add_photo(repo)
    data = ap.load_data()
    matcher = Matcher([x.get("slug") for x in data.get("listings", []) if x.get("slug")])
    by_slug = {}
    for x in data.get("listings", []):
        by_slug[x.get("slug")] = x

    before_dirty = {}
    if args.push:
        before_dirty = dirty_snapshot(repo)

    print("Source: %s" % source)
    print("Repo:   %s" % repo)
    if args.dry_run:
        print("DRY RUN: nothing will be changed.")

    names = list_images(source)
    if not names:
        print("No image files found in %s." % source)
        return 0

    matched = []
    unmatched = []
    for name in names:
        stem = normalize_stem(name)
        res = matcher.match(stem)
        if "slug" in res:
            res["name"] = name
            matched.append(res)
        else:
            unmatched.append((name, res.get("suggestions", [])))

    matched.sort(key=lambda r: (r["slug"], 1 if r["append"] else 0, r["number"], r["name"].lower()))

    # Warn when two files would both become the primary photo of one listing.
    primaries = {}
    for r in matched:
        if not r["append"]:
            primaries.setdefault(r["slug"], []).append(r["name"])

    print("")
    print("Matched %d of %d image file(s):" % (len(matched), len(names)))
    sim_has_photo = {}
    for r in matched:
        listing = by_slug[r["slug"]]
        if r["slug"] not in sim_has_photo:
            sim_has_photo[r["slug"]] = bool(existing_photos(ap, listing))
        if r["append"] and sim_has_photo[r["slug"]]:
            role = "append gallery photo"
        elif r["append"]:
            role = "primary photo (listing has no photo yet)"
            sim_has_photo[r["slug"]] = True
        else:
            role = "primary photo"
            sim_has_photo[r["slug"]] = True
        extra = (" [%s]" % r["note"]) if r["note"] else ""
        warn = ""
        if not r["append"] and len(primaries.get(r["slug"], [])) > 1:
            warn = " [WARNING: more than one primary photo for this listing; the last one wins]"
        print("  %-50s -> %s: %s%s%s" % (r["name"], r["slug"], role, extra, warn))

    if unmatched:
        print("")
        print("Unmatched %d file(s) (left in place):" % len(unmatched))
        for name, sugg in unmatched:
            if sugg:
                print("  %-50s no listing slug matches. Did you mean: %s?" % (name, ", ".join(sugg)))
            else:
                print("  %-50s no listing slug matches." % name)

    if args.dry_run:
        print("")
        print("Dry run finished. Run again without --dry-run to import.")
        return 0

    if not matched:
        print("")
        print("Nothing to import.")
        return 1 if unmatched else 0

    print("")
    processed_dir = os.path.join(source, "processed")
    done = []
    failed = []
    written_all = []
    for r in matched:
        src = os.path.join(source, r["name"])
        print("%s -> %s" % (r["name"], r["slug"]))
        try:
            written = process_one(ap, repo, src, r, date)
        except SystemExit as exc:
            failed.append(r["name"])
            print("  FAILED (exit %s); original left in place" % exc.code)
            continue
        except Exception as exc:  # keep going with the rest of the batch
            failed.append(r["name"])
            print("  FAILED: %s; original left in place" % exc)
            continue
        written_all.extend(written)
        done.append(r)
        if not args.keep:
            if not os.path.isdir(processed_dir):
                os.makedirs(processed_dir)
            dest = unique_dest(processed_dir, r["name"])
            shutil.move(src, dest)
            print("  moved original to %s" % dest)

    ok = True
    if done and not args.no_build:
        print("")
        print("Rebuilding pages...")
        code, text = run([sys.executable, os.path.join(repo, "tools", "build_pages.py")], repo)
        sys.stdout.write(text)
        if code != 0:
            die("build_pages.py failed")
        node_bin = shutil.which("node") if hasattr(shutil, "which") else None
        if node_bin:
            code, text = run([node_bin, os.path.join(repo, "tools", "test_zip.js")], repo)
            sys.stdout.write(text)
            if code != 0:
                ok = False
                print("test_zip.js failed; not pushing.")
        else:
            print("Note: 'node' not found on this machine; skipping tools/test_zip.js.")
            if args.push:
                ok = False
                print("Not pushing because the tests could not run.")

    if args.push and done and ok:
        paths = ["data/sample-data.json", "data/sample-data.js", "images/listings"]
        code, text = git(repo, ["add", "--"] + paths)
        if code != 0:
            die(text)
        code, text = git(repo, ["add", "-u"])
        if code != 0:
            die(text)
        # Leave out unrelated files that were already modified before this run
        # and that the import and rebuild did not touch. Photo files, data, and
        # generated pages stay staged even if an earlier import left them
        # uncommitted, so --push still publishes them.
        for rel in sorted(before_dirty):
            if is_import_output(rel):
                continue
            if snapshot(repo, rel) == before_dirty[rel]:
                git(repo, ["reset", "-q", "--", rel])
                print("Not committing pre-existing change: %s" % rel)
        code, text = git(repo, ["diff", "--cached", "--name-only"])
        if not text.strip():
            print("Nothing to commit.")
        else:
            n = len(done)
            msg = "Import %d listing photo%s" % (n, "" if n == 1 else "s")
            code, text = git(repo, ["commit", "-m", msg])
            if code != 0:
                die(text)
            print(text)
            code, text = git(repo, ["push", "origin", "main"])
            if code != 0:
                die(text)
            print(text)
            print("Pushed: %s" % msg)

    print("")
    print("Imported %d photo(s); %d failed; %d unmatched." % (len(done), len(failed), len(unmatched)))
    return 0 if ok and not failed else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Add or replace a listing photo, resize it, and optionally push to GitHub.

    python3 tools/add_photo.py PHOTO --slug SLUG
    python3 tools/add_photo.py PHOTO --id REAL-0001 --date 2026-12-24 --caption "Storefront" --push

Writes a 1200x800 WebP full image and a 528x368 WebP card thumbnail (the
directory's existing thumbnail size; both are 3:2). If the listing already has
a custom photo, the old full image is copied to
images/listings/archive/<slug>-<YYYY-MM-DD>.webp and recorded in photo_history.

Then rebuilds the site and runs node tools/test_zip.js. With --push, commits
the photo files and data and pushes to origin main.

Python 3.6+. Uses Pillow when it is installed; otherwise ImageMagick (convert
or magick); otherwise ffmpeg.
"""
from __future__ import print_function

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "sample-data.json")
FULL_SIZE = (1200, 800)
THUMB_SIZE = (528, 368)
PLACEHOLDER_MARKERS = ("placeholder-nrv-business",)


def die(msg):
    sys.stderr.write(msg.rstrip() + "\n")
    sys.exit(1)


def load_data():
    with open(DATA, "r") as fh:
        return json.load(fh)


def save_data(data):
    text = json.dumps(data, indent=1, ensure_ascii=True) + "\n"
    tmp = DATA + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(text)
    os.replace(tmp, DATA)


def find_listing(data, listing_id, slug):
    matches = []
    for item in data.get("listings", []):
        if listing_id and item.get("id") == listing_id:
            matches.append(item)
        elif slug and item.get("slug") == slug:
            matches.append(item)
    if not matches:
        die("No listing matched %s" % (listing_id or slug))
    if len(matches) > 1:
        die("More than one listing matched")
    return matches[0]


def is_placeholder(path):
    if not path:
        return True
    base = os.path.basename(path)
    return any(marker in base for marker in PLACEHOLDER_MARKERS)


def current_full(listing):
    photos = listing.get("photos") or []
    if photos:
        return photos[0]
    photo = listing.get("photo") or ""
    if photo and not is_placeholder(photo):
        return photo
    return ""


def which(name):
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        candidate = os.path.join(folder, name)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def run(cmd):
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = proc.communicate()
    if proc.returncode != 0:
        die("Command failed (%s): %s" % (" ".join(cmd), err.decode("utf-8", "replace")))
    return out


def resize_pillow(src, dest, size):
    from PIL import Image
    im = Image.open(src)
    try:
        from PIL import ImageOps
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    elif im.mode == "RGBA":
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    tw, th = size
    sw, sh = im.size
    scale = max(float(tw) / sw, float(th) / sh)
    nw, nh = max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))
    im = im.resize((nw, nh), Image.LANCZOS if hasattr(Image, "LANCZOS") else Image.ANTIALIAS)
    left = max(0, (nw - tw) // 2)
    top = max(0, (nh - th) // 2)
    im = im.crop((left, top, left + tw, top + th))
    im.save(dest, "WEBP", quality=82, method=4)


def resize_imagemagick(src, dest, size):
    tool = which("magick") or which("convert")
    tw, th = size
    cmd = [tool, src, "-auto-orient", "-resize", "%dx%d^" % (tw, th),
           "-gravity", "center", "-extent", "%dx%d" % (tw, th),
           "-quality", "82", dest]
    run(cmd)


def resize_ffmpeg(src, dest, size):
    tw, th = size
    vf = ("scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (tw, th, tw, th))
    cmd = ["ffmpeg", "-y", "-i", src, "-vf", vf, "-frames:v", "1", "-c:v", "libwebp", "-quality", "82", dest]
    run(cmd)


def resize_to(src, dest, size):
    folder = os.path.dirname(dest)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    try:
        import PIL  # noqa: F401
        resize_pillow(src, dest, size)
        return "Pillow"
    except ImportError:
        pass
    if which("magick") or which("convert"):
        resize_imagemagick(src, dest, size)
        return "ImageMagick"
    if which("ffmpeg"):
        resize_ffmpeg(src, dest, size)
        return "ffmpeg"
    die("No image tool found. Install Pillow (python3 -m pip install Pillow) or ImageMagick or ffmpeg.")


def archive_name(slug, date, archive_dir):
    base = "%s-%s" % (slug, date)
    candidate = os.path.join(archive_dir, base + ".webp")
    n = 2
    while os.path.exists(candidate):
        candidate = os.path.join(archive_dir, "%s-%d.webp" % (base, n))
        n += 1
    return candidate


def git(args):
    proc = subprocess.Popen(["git"] + args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = proc.communicate()
    text = (out + err).decode("utf-8", "replace")
    return proc.returncode, text


def main():
    parser = argparse.ArgumentParser(description="Resize a listing photo and update the NRV Directory.")
    parser.add_argument("photo", help="Path to the raw photo")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--slug", help="Listing slug")
    group.add_argument("--id", dest="listing_id", help="Listing id, for example REAL-0001")
    parser.add_argument("--date", help="Photo date YYYY-MM-DD (default: today)")
    parser.add_argument("--caption", default="", help="Optional caption stored with an archived photo")
    parser.add_argument("--append", action="store_true", help="Add as an extra gallery photo without replacing the primary photo")
    parser.add_argument("--push", action="store_true", help="Commit and push to origin main")
    parser.add_argument("--no-build", action="store_true", help="Skip rebuild and tests")
    args = parser.parse_args()

    if not os.path.isfile(args.photo):
        die("Photo not found: %s" % args.photo)
    date = args.date or datetime.date.today().isoformat()
    try:
        datetime.datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        die("--date must be YYYY-MM-DD")

    data = load_data()
    listing = find_listing(data, args.listing_id, args.slug)
    slug = listing["slug"]

    old = current_full(listing)
    existing_photos = [x for x in (listing.get("photos") or []) if x and not is_placeholder(x)]
    archived = None
    added_files = []

    if args.append and existing_photos:
        n = 2
        while True:
            extra_rel = "images/listings/%s-%d.webp" % (slug, n)
            extra_abs = os.path.join(ROOT, extra_rel)
            if not os.path.exists(extra_abs) and extra_rel not in existing_photos:
                break
            n += 1
        tool = resize_to(args.photo, extra_abs, FULL_SIZE)
        existing_photos.append(extra_rel)
        listing["photos"] = existing_photos
        added_files = [extra_rel]
        save_data(data)
        print("Appended gallery photo %s (%dx%d) using %s (%d photos total)" % (
            extra_rel, FULL_SIZE[0], FULL_SIZE[1], tool, len(existing_photos)))
    else:
        full_rel = "images/listings/%s.webp" % slug
        thumb_rel = "images/listings/%s-thumb.webp" % slug
        full_abs = os.path.join(ROOT, full_rel)
        thumb_abs = os.path.join(ROOT, thumb_rel)

        if old and not is_placeholder(old):
            old_abs = os.path.join(ROOT, old)
            if os.path.isfile(old_abs):
                archive_dir = os.path.join(ROOT, "images", "listings", "archive")
                if not os.path.isdir(archive_dir):
                    os.makedirs(archive_dir)
                dest = archive_name(slug, date, archive_dir)
                shutil.copy2(old_abs, dest)
                archived = os.path.relpath(dest, ROOT).replace(os.sep, "/")
                history = listing.get("photo_history")
                if not isinstance(history, list):
                    history = []
                entry = {"src": archived, "date": date}
                if args.caption:
                    entry["caption"] = args.caption
                history.append(entry)
                listing["photo_history"] = history
                print("Archived previous photo to %s" % archived)
            else:
                print("Previous photo %s is recorded but the file is missing; nothing archived." % old)

        tool = resize_to(args.photo, full_abs, FULL_SIZE)
        resize_to(args.photo, thumb_abs, THUMB_SIZE)
        listing["photos"] = [full_rel]
        listing["photo"] = thumb_rel
        added_files = [full_rel, thumb_rel]
        save_data(data)
        print("Wrote %s (%dx%d) and %s (%dx%d) using %s" % (
            full_rel, FULL_SIZE[0], FULL_SIZE[1], thumb_rel, THUMB_SIZE[0], THUMB_SIZE[1], tool))

    if not args.no_build:
        code = subprocess.call([sys.executable, os.path.join(ROOT, "tools", "build_pages.py")], cwd=ROOT)
        if code != 0:
            die("build_pages.py failed")
        node_bin = shutil.which("node")
        if node_bin:
            code = subprocess.call([node_bin, os.path.join(ROOT, "tools", "test_zip.js")], cwd=ROOT)
            if code != 0:
                die("test_zip.js failed")
        else:
            print("Note: 'node' not found on this machine; skipping tools/test_zip.js.")

    if args.push:
        paths = ["data/sample-data.json", "data/sample-data.js"] + added_files
        if archived:
            paths.append(archived)
        code, text = git(["add", "--"] + paths)
        if code != 0:
            die(text)
        # Include rebuilt pages that changed.
        code, text = git(["add", "-u"])
        if code != 0:
            die(text)
        code, text = git(["diff", "--cached", "--name-only"])
        if not text.strip():
            print("Nothing to commit.")
            return
        msg = ("Add gallery photo for %s" if (args.append and len(added_files) == 1) else "Add listing photo for %s") % slug
        code, text = git(["commit", "-m", msg])
        if code != 0:
            die(text)
        print(text)
        code, text = git(["push", "origin", "main"])
        if code != 0:
            die(text)
        print(text)
        print("Pushed photo update for %s" % slug)


if __name__ == "__main__":
    main()

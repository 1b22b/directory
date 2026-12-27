# Listing photos

Add or replace a photo for one listing, resize it, rebuild the site, and optionally push:

```bash
python3 tools/add_photo.py /path/to/photo.jpg --slug expert-auto-repair-calibration --push
```

Use `--id REAL-0001` instead of `--slug` if you prefer the listing id. Optional `--date YYYY-MM-DD` and `--caption "..."` are stored when an older photo is archived.

The script writes:

- `images/listings/<slug>.webp` at 1200x800 (full listing image, 3:2)
- `images/listings/<slug>-thumb.webp` at 528x368 (card thumbnail, same 3:2 shape as the current placeholder thumbnail)

If the listing already has a custom photo, the previous full image is copied to `images/listings/archive/<slug>-<YYYY-MM-DD>.webp` and appended to that listing's `photo_history`. The listing page shows a **Historical Photos** strip only when `photo_history` is not empty.

## Former businesses

A listing may have an optional `former_businesses` array in `data/sample-data.json`:

```json
"former_businesses": [{"name": "Old Name", "years": "1998-2012", "note": "Moved downtown"}]
```

Plain strings are also accepted. The listing page shows **Formerly at this location** only when that array is not empty. Leave the field out, or leave it empty, and nothing is shown.

After editing the data by hand:

```bash
python3 tools/build_pages.py
node tools/test_zip.js
```

Image resizing uses Pillow if installed, otherwise ImageMagick (`convert` or `magick`), otherwise `ffmpeg`. On Linux Mint, `sudo apt install python3-pil` is enough.

## Adding extra gallery photos (`--append`)

To add a 2nd, 3rd, or 4th current photo to a listing's gallery strip without replacing the primary photo or thumbnail:

```bash
python3 tools/add_photo.py /path/to/second-photo.jpg --slug SLUG --append --push
```

The script saves the extra photo as `images/listings/<slug>-2.webp` (then `-3.webp`, etc.) and appends it to `photos` in `data/sample-data.json`.

## Batch import from a folder

`tools/import_photos.py` imports a whole folder of photos at once. Save each photo under the listing's slug (the last part of its listing URL), and add `-2`, `-3`, and so on for extra gallery photos. Put the files in `/home/brian/Desktop/DPhotos`. From `/home/brian/Downloads/directory`:

```bash
python3 tools/import_photos.py --dry-run   # preview matches only; changes nothing
python3 tools/import_photos.py             # import, rebuild, and run the tests
python3 tools/import_photos.py --push      # same, then commit ("Import N listing photos") and push to origin main
```

`./tools/import_photos.py` also works, since the script is executable.

How file names are matched:

- Only image files at the top level of the folder are read. Subfolders (including `processed/`) and hidden files are ignored. Accepted extensions, in any case: `.jpg`, `.jpeg`, `.png`, `.webp`, `.tif`, `.tiff`, `.bmp`, `.heic`.
- A trailing `.html` is ignored, so `expert-auto-repair-calibration.html.jpg` (saved from a listing URL) matches `expert-auto-repair-calibration`.
- The name is first checked against the listing slugs exactly. Some slugs themselves end in a number, such as `camino-viejo-mexican-grill-2`, so `camino-viejo-mexican-grill-2.jpg` is the primary photo of that listing, not a gallery photo.
- Otherwise, a name ending in `-2`, `-3`, `-4`, ... whose first part is a slug becomes an extra gallery photo of that listing (same as `add_photo.py --append`). If the listing has no custom photo yet, that file becomes its primary photo instead.
- Capital letters and spaces are tolerated: `460 Auto Sales.PNG` matches `460-auto-sales`.
- A name that matches nothing is listed as unmatched, with up to 3 similar slugs as suggestions, and is left where it is. The rest of the batch still runs.
- For each listing, the primary photo is processed before its `-2`, `-3`, ... gallery photos, in numeric order.

Each photo is converted with the same code as `add_photo.py`: a 1200x800 WebP full image and a 528x368 WebP thumbnail for a primary photo, or a 1200x800 WebP for a gallery photo. A replaced primary photo is archived to `images/listings/archive/` and recorded in `photo_history`, as with `add_photo.py`. `data/sample-data.json` is updated as each photo is imported, and `build_pages.py` and `test_zip.js` run only once, after the whole batch.

After a successful import, each processed original is moved to `DPhotos/processed/`, so running the script again does not import it twice. If `processed/` already has a file with that name, a timestamp is added to the moved file's name so nothing is overwritten. A file that fails to convert stays in `DPhotos`.

Options:

- `--source FOLDER` or a positional folder: use a different photo folder.
- `--repo FOLDER`: use a different copy of the directory repo. By default the script uses the repo it lives in (`/home/brian/Downloads/directory` on your machine), or `/home/brian/Downloads/directory` if it is run from somewhere else.
- `--keep`: leave processed originals in the photo folder instead of moving them to `processed/`.
- `--no-build`: import the photos but skip `build_pages.py` and `test_zip.js`, for example to look at the results first. Run `python3 tools/build_pages.py` and `node tools/test_zip.js` yourself afterwards. `--push` cannot be combined with `--no-build`.
- `--date YYYY-MM-DD`: date recorded for archived photos (default: today).

With `--push`, the commit includes the listing photos, `data/sample-data.json`, `data/sample-data.js`, and the rebuilt pages, including photos imported earlier without `--push`. Other files that already had uncommitted changes before the run, such as edits to the README, are left out of the commit.

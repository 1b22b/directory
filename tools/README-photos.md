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

# NRV Directory: design prototype

The listings are real businesses and places. The site is meant to be served by GitHub Pages at https://nrvdirectory.com/ and is open to search engines (`NOINDEX = False` in `tools/build_pages.py`).

The repository holds only public data: real listings with public fields. Hidden listings and internal fields are kept privately outside the repository and are used only to generate private reports.

## Preview locally

    git pull
    python3 -m http.server        # then open http://localhost:8000/

(Serving over http matters for the county pages, which use folder links like `giles/`.)

## Rebuild the pages

    python3 tools/build_pages.py

Standard library only; works on Python 3.6 and newer. It reads `data/sample-data.json` and writes `index.html`, one page per county
(`giles/`, `pulaski/`, `montgomery/`, `floyd/`, `radford/` (City of Radford), `tazewell/`, `bland/`, `mercer-wv/`, `monroe-wv/`, `summers-wv/`), every `listing/<slug>.html`,
`sitemap.xml`, and `robots.txt`. Each county page pre-renders that county's listings and its category tiles into the HTML so search engines
can read them; `js/app.js` adds the live ZIP/keyword search on top. SEO titles and meta descriptions per county are in the `LOCALITIES` list
at the top of the script. Re-run it after every data edit.

Tests: `node tools/test_zip.js` (distance sorting, online checkbox, West Virginia, built pages, sitemap).

## Files

- `data/sample-data.json` the public listings (real listings only, public fields only) and the 12 categories. Each listing has a `state` (VA or WV), `photos` (empty = show the placeholder) and `photo` (list thumbnail)
- `data/zips.json` ZIP centroids for the region, including Mercer and Monroe counties, WV, and Tazewell County, VA (Census 2025 ZCTA gazetteer, public domain; Tazewell ZIPs chosen with the Census 2020 ZCTA-county relationship file); `data/*.js` copies so pages also work from disk
- `data/listing-spreadsheet-template.{xlsx,csv}` the spreadsheet for gathering real listing data
- `img/placeholder-nrv-business.{svg,png,webp}` 3:2 "Your Listing Image Here" placeholder (1200x800); `...-thumb.*` the 528x368 compact version for list thumbnails (same shape as the 132x92 thumbnail slot, so nothing is letterboxed)
- `js/search.js` haversine and filtering; `js/app.js` page behaviour (county pages set `window.NRV_SCOPE`)
- `tools/make_sample_data.py` old dev tool that regenerated the sample data (needs the Census gazetteer text file, which is not in git). Do not run it now: it would overwrite the real listings
- `listing/pitch-a|b|c.html`, `pitches.html` the three Draft 3 design pitches, kept for reference (static, not rebuilt)
- `photo-credits.csv` credits for the Wikimedia Commons photos

To hide the site from search engines again, set `NOINDEX = True` in `tools/build_pages.py` and rebuild.
Data-gathering rule: searches skip photos and only fill the spreadsheet; Brian adds photos later.

## Coverage report (`reports/`)

Every build (`python3 tools/build_pages.py`) rewrites two files from the public data that show where the directory has data and where it has holes:

- `reports/coverage.csv`: one row per subcategory and locality, for all 10 localities (Giles, Pulaski, Montgomery, Floyd, City of Radford, Tazewell, Bland, Mercer WV, Monroe WV, Summers WV).
  Columns: `top_category`, `subcategory`, `locality`, `real`, `latest_date_verified` (the newest `date_verified` among the real listings in that row; blank if none).
  Open it in a spreadsheet and filter or sort to find gaps. A listing in two subcategories is counted in both rows, so column totals can be higher than the number of listings.
- `reports/coverage.md`: a readable summary in two parts.
  1. **Top category by locality**: real counts per top category and locality.
  2. **Holes**: each top category or subcategory that has 0 real listings in a locality.

The `reports/` folder holds public counts only. It is left out of `sitemap.xml`, and `robots.txt` has `Disallow: /reports/`. Do not edit the report files by hand; change the data and rebuild.

## Hidden listings and internal fields

Hidden listings (businesses that were seen somewhere but not confirmed, kept so Brian can investigate them later) and the internal
fields `note`, `web_presence` and `web_presence_note` are **not** in this repository. They are kept in a private store outside it.
`tools/build_pages.py` stops with an error if `data/sample-data.json` contains a listing that is not real or any of those fields.

To publish a hidden listing after checking it, add it to `data/sample-data.json` as a normal real listing (without the internal fields),
run `python3 tools/build_pages.py`, then `node tools/test_zip.js`, and commit and push.

Missing fields are filled with safe defaults when the page is built (placeholder image, no description), and a missing map position
comes from the ZIP center point, or from a ZIP named for the town if the entry has no ZIP.

## Public data page (`about-the-data/`)

`tools/build_pages.py` also writes `about-the-data/index.html` and `about-the-data/public-counts.csv`: counts of real, verified public listings by top category and locality, and by subcategory and locality, with the latest verification date. It counts only real listings. Localities with no real listings yet are listed as "coming soon". The page is linked only from a small "About the data" link in the footer, and is in the sitemap.

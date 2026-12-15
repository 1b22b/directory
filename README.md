# NRV Directory: design prototype

Nothing here is live. The listings are real businesses and places (plus hidden unverified entries); the invented sample listings that were used for design testing have been deleted. Not on GitHub Pages, no domain attached.

## Preview locally

    git pull
    python3 -m http.server        # then open http://localhost:8000/

(Serving over http matters for the county pages, which use folder links like `giles/`.)

## Rebuild the pages

    python3 tools/build_pages.py

Standard library only; works on Python 3.6 and newer. It reads `data/sample-data.json` and writes `index.html`, one page per county
(`giles/`, `pulaski/`, `montgomery/`, `floyd/`, `radford/` (City of Radford), `tazewell/`, `mercer-wv/`, `monroe-wv/`), every `listing/<slug>.html`,
`sitemap.xml`, and `robots.txt`. Each county page pre-renders that county's listings and its category tiles into the HTML so search engines
can read them; `js/app.js` adds the live ZIP/keyword search on top. SEO titles and meta descriptions per county are in the `LOCALITIES` list
at the top of the script. Re-run it after every data edit.

Tests: `node tools/test_zip.js` (distance sorting, online checkbox, West Virginia, built pages, sitemap).

## Files

- `data/sample-data.json` the listings (real and hidden unverified; no sample listings remain) and the 12 categories. Each listing has a `state` (VA or WV), `photos` (empty = show the placeholder) and `photo` (list thumbnail)
- `data/zips.json` ZIP centroids for the region, including Mercer and Monroe counties, WV, and Tazewell County, VA (Census 2025 ZCTA gazetteer, public domain; Tazewell ZIPs chosen with the Census 2020 ZCTA-county relationship file); `data/*.js` copies so pages also work from disk
- `data/listing-spreadsheet-template.{xlsx,csv}` the spreadsheet for gathering real listing data
- `img/placeholder-nrv-business.{svg,png,webp}` 3:2 "NRV Business" placeholder (1200x800); `...-thumb.*` the 528x368 version for list thumbnails (same shape as the 132x92 thumbnail slot, so nothing is letterboxed)
- `js/search.js` haversine and filtering; `js/app.js` page behaviour (county pages set `window.NRV_SCOPE`)
- `tools/make_sample_data.py` old dev tool that regenerated the sample data (needs the Census gazetteer text file, which is not in git). Do not run it now: it would overwrite the real listings
- `listing/pitch-a|b|c.html`, `pitches.html` the three Draft 3 design pitches, kept for reference (static, not rebuilt)
- `photo-credits.csv` credits for the Wikimedia Commons photos

Before launch: finish checking the unverified entries, set `NOINDEX = False` in `tools/build_pages.py`, rebuild, and geocode real addresses.
Data-gathering rule: searches skip photos and only fill the spreadsheet; Brian adds photos later.

## Coverage report (`reports/`)

Every build (`python3 tools/build_pages.py`) rewrites two files that show where the directory has data and where it has holes:

- `reports/coverage.csv`: one row per subcategory and locality, for all 8 localities (Giles, Pulaski, Montgomery, Floyd, City of Radford, Tazewell, Mercer WV, Monroe WV).
  Columns: `top_category`, `subcategory`, `locality`, `real`, `unverified`, `sample`, `latest_date_verified` (the newest `date_verified` among the real listings in that row; blank if none).
  Open it in a spreadsheet and filter or sort to find gaps. A listing in two subcategories is counted in both rows, so column totals can be higher than the number of listings.
  Unverified entries that have no subcategory (most unverified restaurants and auto shops) are not in the CSV rows, but they are counted in the top-category grid and listed in part 3 of the Markdown report.
- `reports/coverage.md`: a readable summary in three parts.
  1. **Top category by locality**: real/unverified counts per top category and locality, like a progress table.
  2. **Holes**: each top category or subcategory that has 0 real listings in a locality, followed by a "Still on sample data" part, which now says there are none (the sample listings were deleted).
  3. **Unverified entries**: the hidden entries grouped by locality, each with its name, category, town, and note, so they can be checked one by one.

  4. **Web presence**: counts of each listing's `web_presence` per locality, and a pitch list of non-chain listings that are `social_only`, `directory_only` or `broken`.

`web_presence` (with an optional `web_presence_note`) is an internal field on every listing in `data/sample-data.json`: `own_site` (a working site of its own), `chain` (corporate or chain location page), `social_only` (Facebook or social media only), `directory_only` (known only from directories, lists or registries), `broken` (site dead, for sale, spam or not loading), or `unknown`. It is not shown on any page and is stripped from `data/sample-data.js`. Set it on every new listing; the first backfill was done from the website field, notes and sources, so spot-check it before relying on it for outreach.

The `reports/` folder is not part of the public site: it is left out of `sitemap.xml`, and `robots.txt` has `Disallow: /reports/`. Do not edit the report files by hand; change the data and rebuild.

## Unverified listings (hidden)

`data/sample-data.json` also holds entries with `"status": "unverified"`: businesses that were seen somewhere but not confirmed.
They are kept so Brian can investigate them later. Each has a `note` saying why it is unverified and where it was seen.

Unverified entries are never shown: `tools/build_pages.py` leaves them out of every page, the tile counts, the listing pages, and `sitemap.xml`,
and writes `data/sample-data.js` (the copy the browser loads) without them. `js/app.js` and `js/search.js` also skip any unverified entry.

To publish one after checking it:

1. In `data/sample-data.json`, change its `"status"` to `"real"`. Add or correct any fields you confirmed (address, phone, website, hours, description, source, source_url, date_verified).
2. Run `python3 tools/build_pages.py`, then `node tools/test_zip.js`.
3. Commit and push.

Missing fields are filled with safe defaults when the page is built (placeholder image, no description), and a missing map position
comes from the ZIP center point, or from a ZIP named for the town if the entry has no ZIP.

## Public data page (`about-the-data/`)

`tools/build_pages.py` also writes `about-the-data/index.html` and `about-the-data/public-counts.csv`: counts of real, verified public listings by top category and locality, and by subcategory and locality, with the latest verification date. It counts only real listings and never shows unverified entries, notes, `web_presence` or sample counts. Localities with no real listings yet are listed as "coming soon". The page is linked only from a small "About the data" link in the footer, is in the sitemap, and is noindex like the rest of the site.

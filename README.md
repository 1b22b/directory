# NRV Directory: Draft 4 design prototype (sample data only)

Open `index.html` in a browser (double-click works; no server needed). Nothing here is live and every listing is invented.

- `index.html` landing page: logo, 12 category tiles, ZIP/category/online search, results list
- `listing/<slug>.html` one page per sample listing, built with design B (gallery and sidebar), the template Brian chose
- `listing/pitch-a.html`, `pitch-b.html`, `pitch-c.html` the three Draft 3 design pitches, kept for reference; `pitches.html` links them
- `img/placeholder-nrv-business.{svg,png,webp}` the 3:2 "NRV Business" placeholder for listings without a photo (1200x800)
- `img/placeholder-nrv-business-thumb.{svg,png,webp}` square version for the landing-page list thumbnails (320x320)
- `data/sample-data.json` the 40 sample listings and 12 categories. Each listing has `photos` (empty for now = show the placeholder) and `photo` (landing thumbnail)
- `data/listing-spreadsheet-template.{xlsx,csv}` the spreadsheet for gathering real listing data later (with a "columns" sheet)
- `data/zips.json` NRV ZIP centroids (Census 2025 ZCTA gazetteer, public domain); `data/*.js` copies so the page works from disk
- `photo-credits.csv` author, source link, and license for the Wikimedia Commons photos used as landing-page backgrounds and in the pitch pages
- `js/search.js` haversine + filtering (tested by `node tools/test_zip.js`)
- `tools/build.py` regenerates data, listing pages, sitemap, and thumbnails (`python3 tools/build.py`)

Rule for data gathering: searches skip photos and only fill the spreadsheet. Brian adds photos later.
Before launch: replace the sample data, remove the `noindex` meta tags and the sample banner, and geocode real addresses.

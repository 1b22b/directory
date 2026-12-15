#!/usr/bin/env python3
"""Builds every page of the NRV Directory from data/sample-data.json.

    python3 tools/build_pages.py

Writes (all paths relative to the repo root):
  index.html                       landing page (all listings pre-rendered)
  giles/index.html, pulaski/, montgomery/, floyd/, radford/, tazewell/, mercer-wv/, monroe-wv/
                                   one page per county, with that county's 12 category tiles and
                                   its listings pre-rendered as plain HTML (search engines see them);
                                   js/app.js then layers the live ZIP/keyword search on top
  listing/<slug>.html              one page per listing (design B)
  sitemap.xml, robots.txt

Standard library only; written for Python 3.6 and newer. Re-run it after editing the data file.
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://nrvdirectory.com"
PLACEHOLDER = "img/placeholder-nrv-business.svg"
PLACEHOLDER_THUMB = "img/placeholder-nrv-business-thumb.svg"
PLACEHOLDER_ALT = "NRV Business: no photo yet"
NOINDEX = True   # sample data: set to False for launch (removes the noindex meta tag)

# slug -> page details. "county" must match the "county" field in the data.
LOCALITIES = [
    {"slug": "giles", "county": "Giles", "state": "VA", "name": "Giles County", "full": "Giles County, Virginia",
     "towns": "Pearisburg, Narrows, Pembroke, Rich Creek, and Ripplemead",
     "title": "Giles County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Giles County, Virginia, including Pearisburg, Narrows, Pembroke, and Rich Creek. Enter a ZIP code to see what is closest."},
    {"slug": "pulaski", "county": "Pulaski", "state": "VA", "name": "Pulaski County", "full": "Pulaski County, Virginia",
     "towns": "the Town of Pulaski, Dublin, and the surrounding county",
     "title": "Pulaski County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Pulaski County, Virginia, including Pulaski and Dublin. Enter a ZIP code to see what is closest."},
    {"slug": "montgomery", "county": "Montgomery", "state": "VA", "name": "Montgomery County", "full": "Montgomery County, Virginia",
     "towns": "Blacksburg, Christiansburg, and the surrounding county",
     "title": "Montgomery County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Montgomery County, Virginia, including Blacksburg and Christiansburg. Enter a ZIP code to see what is closest."},
    {"slug": "floyd", "county": "Floyd", "state": "VA", "name": "Floyd County", "full": "Floyd County, Virginia",
     "towns": "the Town of Floyd and the surrounding county",
     "title": "Floyd County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, farms, and public services in Floyd County, Virginia. Enter a ZIP code to see what is closest."},
    {"slug": "radford", "county": "Radford", "state": "VA", "name": "City of Radford", "full": "City of Radford, Virginia",
     "towns": "the independent city of Radford",
     "title": "City of Radford, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in the City of Radford, Virginia. Enter a ZIP code to see what is closest."},
    {"slug": "tazewell", "county": "Tazewell", "state": "VA", "name": "Tazewell County", "full": "Tazewell County, Virginia",
     "towns": "Tazewell, North Tazewell, Bluefield, Richlands, Cedar Bluff, and the surrounding county",
     "title": "Tazewell County, VA Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Tazewell County, Virginia, including Tazewell, North Tazewell, Bluefield, and Richlands. Enter a ZIP code to see what is closest."},
    {"slug": "mercer-wv", "county": "Mercer", "state": "WV", "name": "Mercer County, WV", "full": "Mercer County, West Virginia",
     "towns": "Bluefield, Princeton, Athens, and the surrounding county",
     "title": "Mercer County, WV Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, parks, and public services in Mercer County, West Virginia, including Bluefield, Princeton, and Athens. Enter a ZIP code to see what is closest."},
    {"slug": "monroe-wv", "county": "Monroe", "state": "WV", "name": "Monroe County, WV", "full": "Monroe County, West Virginia",
     "towns": "Union, Peterstown, Lindside, and the surrounding county",
     "title": "Monroe County, WV Directory: Local Businesses, Artists & Services | NRV Directory",
     "meta": "Find local businesses, artists, farms, and public services in Monroe County, West Virginia, including Union, Peterstown, and Lindside. Enter a ZIP code to see what is closest."},
]
HOME_TITLE = "NRV Directory | Businesses, artists, and resources in the New River Valley"
HOME_META = ("Find local businesses, artists, parks, and public services in Giles, Pulaski, Montgomery, Floyd, and Tazewell counties "
             "and the city of Radford, Virginia, plus Mercer and Monroe counties, West Virginia. Enter a ZIP code to see the closest.")
HOME_TAG = ("Businesses, artists, and resources in Giles, Pulaski, Montgomery, Floyd, and Tazewell counties and the city of Radford, Virginia, "
            "and in Mercer and Monroe counties, West Virginia.")

LOGO_SVG = '''<svg class="logo" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 120" role="img" aria-label="NRV Directory">
  <title>NRV Directory</title>
  <defs><clipPath id="badgeclip"><circle cx="60" cy="60" r="52"/></clipPath></defs>
  <circle cx="60" cy="60" r="55" fill="#fbf7ec" stroke="#8a1f12" stroke-width="4"/>
  <g clip-path="url(#badgeclip)">
    <circle cx="86" cy="36" r="9" fill="#e7b04a"/>
    <path d="M0 78 L28 44 L46 64 L70 34 L120 86 L120 120 L0 120 Z" fill="#3d5a3a"/>
    <path d="M0 90 L34 58 L54 76 L78 50 L120 96 L120 120 L0 120 Z" fill="#5f7f55" opacity=".9"/>
    <path d="M-4 92 C14 80 26 104 44 92 S72 82 88 94 S110 98 126 88 L126 124 L-4 124 Z" fill="#2f6f9f"/>
    <path d="M6 100 C20 94 30 108 46 100 S74 94 90 102 S108 104 118 98" fill="none" stroke="#9cc7e4" stroke-width="2.4" stroke-linecap="round"/>
  </g>
  <text x="132" y="68" font-family="Garamond12R, Garamond, 'EB Garamond', Georgia, serif" font-size="62" font-weight="700" fill="#1f1b16" letter-spacing="2">NRV</text>
  <text x="134" y="98" font-family="Garamond12R, Garamond, 'EB Garamond', Georgia, serif" font-size="29" fill="#8a1f12" letter-spacing="7">DIRECTORY</text>
  <path d="M136 108 C160 100 176 116 200 108 S246 100 270 108 S316 116 340 108 S376 102 396 108" fill="none" stroke="#2f6f9f" stroke-width="3" stroke-linecap="round"/>
  <path d="M296 20 l4 9 10 1 -7.5 6.5 2.5 9.5 -9 -5.5 -9 5.5 2.5 -9.5 -7.5 -6.5 10 -1 z" fill="#e7b04a" stroke="#8a1f12" stroke-width="1.5" transform="translate(40 -8) scale(.9)"/>
</svg>'''

WAVY = ('<svg class="wavy" viewBox="0 0 900 14" preserveAspectRatio="none" aria-hidden="true"><path d="M0 7 C45 0 70 14 112 7 '
        'S180 0 225 7 S292 14 337 7 S405 0 450 7 S517 14 562 7 S630 0 675 7 S742 14 787 7 S855 0 900 7" fill="none" stroke="#2f6f9f" stroke-width="2.5"/></svg>')

CAT = {}   # id -> category dict, filled by main()


def esc(s):
    return html.escape(str(s), quote=True)


def write(rel, text):
    path = os.path.join(ROOT, rel)
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def county_label(l):
    if l["county"] == "Radford":
        return "City of Radford, " + l.get("state", "VA")
    c = "City of Radford" if l["county"] == "Radford" else l["county"] + " County"
    return "%s, %s" % (c, l.get("state", "VA"))


def place(l):
    """'Pearisburg, Giles County, VA'; for the city of Radford just 'Radford, VA'."""
    if l["county"] == "Radford" and l["town"] == "Radford":
        return "Radford, " + l.get("state", "VA")
    return "%s, %s" % (l["town"], county_label(l))


def is_real(l):
    return l.get("status") == "real"


def has_sample(listings):
    return any(not is_real(l) for l in listings)


def is_sample(listings):
    return bool(listings) and all(l.get("status") == "sample" for l in listings)


def icon(cid, size=22):
    c = CAT[cid]
    return ('<span class="cat-dot" style="background:%s"><svg viewBox="0 0 24 24" width="%d" height="%d" fill="none" stroke="#fff" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg></span>') % (c["color"], size, size, c["icon"])


def robots_meta():
    return '<meta name="robots" content="noindex"><!-- sample data: set NOINDEX = False in tools/build_pages.py for launch -->\n' if NOINDEX else ""


# ---------------------------------------------------------------- shared page pieces
def locales_nav(base, current=None):
    items = []
    for loc in LOCALITIES:
        if loc["slug"] == current:
            items.append('<li><span aria-current="page">%s</span></li>' % esc(loc["name"]))
        else:
            items.append('<li><a href="%s%s/">%s</a></li>' % (base, loc["slug"], esc(loc["name"])))
    return '<nav class="locales" aria-label="Counties and cities"><ul>%s</ul></nav>' % "".join(items)


def tiles_html(listings, sample):
    counts = {}
    for l in listings:
        for c in l["categories"]:
            counts[c] = counts.get(c, 0) + 1
    out = []
    word = "listing"
    for c in CAT.values():
        n = counts.get(c["id"], 0)
        out.append('<li><button class="tile" type="button" data-cat="%s" aria-pressed="false" style="--c:%s"%s>%s<span><b>%s</b><small>%d %s%s</small></span></button></li>'
                   % (c["id"], c["color"], "" if n else " disabled", icon(c["id"], 26), esc(c["name"]), n, word, "" if n == 1 else "s"))
    return "".join(out)


def doc_li(l, base, sample):
    c = CAT[l["categories"][0]]
    cats = " ".join('%s<span>%s</span>' % (icon(i, 12), esc(CAT[i]["name"])) for i in l["categories"])
    if l["online_only"]:
        where = '<span class="pill online">Online</span><span>Serves the area; based in %s</span>' % esc(l["town"])
    else:
        where = '<span>%s</span>' % esc(place(l))
    thumb = l["photo"] if l["photo"].startswith("img/") else "images/thumbs/%s-320.jpg" % l["photo"]
    tags = "".join("<li>%s</li>" % esc(t) for t in l["tags"] + l["subcategories"])
    return ('<li class="doc" style="--c:%s" id="%s"><a class="th" href="%slisting/%s.html" tabindex="-1" aria-hidden="true"><img src="%s%s" alt="" loading="lazy"></a>'
            '<div class="bd"><h3><a href="%slisting/%s.html">%s</a></h3><p class="meta">%s%s</p><p class="meta">%s</p><p class="desc">%s.</p><ul class="tags">%s</ul></div></li>'
            % (c["color"], esc(l["slug"]), base, esc(l["slug"]), base, thumb, base, esc(l["slug"]), esc(l["name"]),
               '<span class="pill">Sample</span>' if not is_real(l) else "", where, cats,
               esc(l["description"].split(". ")[0]), tags))


def landing_page(listings, loc=None):
    """Landing page (loc=None) or a county page."""
    base = "../" if loc else ""
    sample = is_sample(listings)
    mixed = has_sample(listings)
    if loc:
        title, meta = loc["title"], loc["meta"]
        canon = "%s/%s/" % (DOMAIN, loc["slug"])
        n = len(listings)
        intro = ("Businesses, artists, parks, and public services in %s, including %s. "
                 "%d listing%s below; enter a ZIP code to sort by distance.") % (loc["full"], loc["towns"], n, "" if n == 1 else "s")
        head_block = ('<a href="../index.html" aria-label="NRV Directory home">%s</a>\n<h1 class="sr-only">%s</h1>'
                      % (LOGO_SVG, esc(loc["full"])))
        scope = '<script>window.NRV_BASE="../";window.NRV_SCOPE={county:%s,state:%s};</script>' % (json.dumps(loc["county"]), json.dumps(loc["state"]))
        default_radius = 0
        crumbs = '<nav class="crumbs top" aria-label="Breadcrumb"><a href="../index.html">Home</a> &rsaquo; <span>%s</span></nav>' % esc(loc["name"])
        ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": loc["title"], "url": canon, "description": meta,
              "mainEntity": {"@type": "ItemList", "itemListElement": [
                  {"@type": "ListItem", "position": i + 1, "url": "%s/listing/%s.html" % (DOMAIN, l["slug"]), "name": l["name"]} for i, l in enumerate(listings)]}}
        bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "NRV Directory", "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": loc["name"], "item": canon}]}
    else:
        title, meta = HOME_TITLE, HOME_META
        canon = DOMAIN + "/"
        head_block = '%s\n<h1 class="sr-only">NRV Directory</h1>' % LOGO_SVG
        scope = '<script>window.NRV_BASE="";window.NRV_SCOPE=null;</script>'
        default_radius = 25
        crumbs = ""
        ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "NRV Directory", "url": canon}
        bc = None
    radius_opts = "".join('<option value="%s"%s>%s</option>' % (v, " selected" if v == default_radius else "", t) for v, t in
                          [(5, "5 miles"), (10, "10 miles"), (25, "25 miles"), (50, "50 miles"), (0, "Any distance")])
    ld_tags = '<script type="application/ld+json">%s</script>\n' % json.dumps(ld, indent=1)
    if bc:
        ld_tags += '<script type="application/ld+json">%s</script>\n' % json.dumps(bc, indent=1)
    status = "%d listing%s, sorted by name. Enter a ZIP code to sort by distance." % (len(listings), "" if len(listings) == 1 else "s")
    if mixed:
        bar = ('<div class="sample-bar">Prototype. Listings marked "Sample" are invented for design testing; the others are real businesses.</div>'
               if any(is_real(l) for l in listings) else
               '<div class="sample-bar">Design prototype with invented sample data. None of these listings are real. <a href="%spitches.html">See the three listing-page designs</a></div>' % base)
    else:
        bar = ""
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(meta)s">
%(robots)s<link rel="canonical" href="%(canon)s">
<meta property="og:type" content="website"><meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(meta)s"><meta property="og:url" content="%(canon)s">
<link rel="stylesheet" href="%(base)scss/site.css"><link rel="stylesheet" href="%(base)scss/landing.css">
%(ld)s</head>
<body>
%(bar)s
<header class="masthead">
%(head)s
<div class="riverbar">%(wavy)s
<form class="hero-search" id="hero-search" role="search">
<label class="sr-only" for="zip">ZIP code</label>
<input class="zip" id="zip" inputmode="numeric" maxlength="5" placeholder="Enter your ZIP code" autocomplete="postal-code">
<button class="btn go" type="submit">Search</button>
<button class="btn" id="locate" type="button">Use my location</button>
</form></div>
%(locales)s
</header>
<main class="wrap">
%(crumbs)s<ul class="tiles" id="tiles">%(tiles)s</ul>

<h2 class="sec" id="search" style="margin-top:22px">Find what is closest</h2>
<section class="search" aria-label="Search">
<div class="controls">
<label class="field">Distance<select id="radius">%(radius)s</select></label>
<label class="field">Category<select id="category"></select></label>
<label class="field">Name or keyword<input id="q" placeholder="plumber, pottery, camping"></label>
<button class="btn" id="random" type="button">Random local find</button>
<button class="btn" id="reset" type="button">Reset</button>
</div>
<label class="check"><input type="checkbox" id="online"> Include online listings regardless of distance</label>
</section>
<p class="status" id="status" aria-live="polite">%(status)s</p>
<ul class="doc-list" id="results">%(items)s</ul>
<p class="pitches">Prototype notes: ZIP distances use Census ZIP-area center points, so they are approximate. Sample listing positions are the town ZIP center plus a small offset; real entries would be geocoded once.</p>
</main>
<footer class="footband">%(locales)s<p>New River Directory, prototype. Not live. Photos from Wikimedia Commons are credited in <a href="%(base)sphoto-credits.csv">photo-credits.csv</a>.</p><p class="data-link"><a href="%(base)sabout-the-data/">About the data</a></p></footer>
%(scope)s<script src="%(base)sdata/sample-data.js"></script><script src="%(base)sdata/zips.js"></script>
<script src="%(base)sjs/search.js"></script><script src="%(base)sjs/app.js"></script>
</body></html>
''' % dict(title=esc(title), meta=esc(meta), robots=robots_meta(), canon=canon, base=base, ld=ld_tags, head=head_block, wavy=WAVY,
           locales=locales_nav(base, loc["slug"] if loc else None), crumbs=crumbs, tiles=tiles_html(listings, sample), bar=bar, radius=radius_opts,
           status=status, items="".join(doc_li(l, base, sample) for l in listings), scope=scope)


# ---------------------------------------------------------------- listing pages (design B)
def jsonld(l, abs_img):
    d = {"@context": "https://schema.org", "@type": l["schema_type"], "name": l["name"], "description": l["description"],
         "url": "%s/listing/%s.html" % (DOMAIN, l["slug"])}
    if abs_img:
        d["image"] = abs_img
    if l["online_only"]:
        d["areaServed"] = {"@type": "AdministrativeArea", "name": "New River Valley"}
        d["address"] = {"@type": "PostalAddress", "addressLocality": l["town"], "addressRegion": l["state"], "addressCountry": "US"}
    else:
        d["address"] = {"@type": "PostalAddress", "addressLocality": l["town"], "addressRegion": l["state"],
                        "postalCode": l["zip"], "addressCountry": "US"}
        if l.get("address"):
            d["address"]["streetAddress"] = l["address"]
        d["geo"] = {"@type": "GeoCoordinates", "latitude": l["lat"], "longitude": l["lon"]}
        if l.get("phone"):
            d["telephone"] = l["phone"]
    if l.get("website"):
        d["sameAs"] = [l["website"]]
    return d


def loc_for(l):
    for loc in LOCALITIES:
        if loc["county"] == l["county"] and loc["state"] == l["state"]:
            return loc
    return None


def breadcrumb(l):
    c = CAT[l["categories"][0]]
    loc = loc_for(l)
    items = [("NRV Directory", DOMAIN + "/")]
    if loc:
        items.append((loc["name"], "%s/%s/" % (DOMAIN, loc["slug"])))
    items.append((c["name"], "%s/?category=%s" % (DOMAIN, c["id"])))
    elems = [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]
    elems.append({"@type": "ListItem", "position": len(items) + 1, "name": l["name"]})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": elems}


def facts_dl(l):
    rows = []
    if l["online_only"]:
        rows.append(("Where", esc("Online. Serves the New River Valley (based in %s, %s)" % (l["town"], county_label(l)))))
    elif l.get("address"):
        rows.append(("Address", esc("%s, %s, %s %s" % (l["address"], l["town"], l["state"], l["zip"]))))
    else:
        rows.append(("Location", esc("%s, %s" % (l["town"], county_label(l)))))
        rows.append(("County", esc(county_label(l))))
    if l.get("phone"):
        rows.append(("Phone", esc(l["phone"])))
    if l.get("website"):
        rows.append(("Website", '<a href="%s" rel="nofollow noopener">%s</a>' % (esc(l["website"]), esc(l["website"].replace("https://", "")))))
    if l.get("hours_note"):
        rows.append(("Hours", esc(l["hours_note"])))
    if l.get("date_verified"):
        rows.append(("Last verified", esc(l["date_verified"]) + ("" if is_real(l) else " (sample)")))
    if is_real(l) and l.get("source_url"):
        rows.append(("Source", '%s (<a href="%s" rel="nofollow noopener">source page</a>)' % (esc(l["source"]), esc(l["source_url"]))))
    elif l.get("source"):
        rows.append(("Source", esc(l["source"])))
    return '<dl class="facts">' + "".join("<dt>%s</dt><dd>%s</dd>" % (k, v) for k, v in rows) + "</dl>"


def listing_page(l):
    cname = CAT[l["categories"][0]]["name"]
    sub = l["subcategories"][0] if l["subcategories"] else CAT[l["categories"][0]]["name"]
    loc = loc_for(l)
    where = "online, serving the New River Valley" if l["online_only"] else "%s, %s" % (l["town"], loc["full"] if loc else county_label(l))
    desc = "%s: %s listing in %s.%s" % (l["name"], sub.lower(), where, " Sample data for design testing." if not is_real(l) else "")
    abs_img = "" if not l.get("photos") else "%s/%s" % (DOMAIN, l["photos"][0])
    title = "%s | %s in %s | NRV Directory" % (l["name"], sub, ("%s, %s" % (l["town"], l["state"])) if not l["online_only"] else "the NRV")
    imgs = [("../" + x, "") for x in l.get("photos", [])] or [("../" + PLACEHOLDER, PLACEHOLDER_ALT)]
    many = len(imgs) > 1
    thumbs = cap = script = ""
    if many:
        thumbs = '<div class="g-thumbs">' + "".join(
            '<button type="button" class="g-thumb%s" data-src="%s" data-alt="%s"><img src="%s" alt="%s" loading="lazy"></button>'
            % (" on" if i == 0 else "", a, esc(alt), a, esc(alt)) for i, (a, alt) in enumerate(imgs)) + "</div>"
        script = ("<script>(function(){var m=document.getElementById('gmain'),c=document.getElementById('gcap');var bs=document.querySelectorAll('.g-thumb');"
                  "for(var i=0;i<bs.length;i++){bs[i].addEventListener('click',function(){for(var j=0;j<bs.length;j++)bs[j].classList.remove('on');this.classList.add('on');"
                  "m.src=this.getAttribute('data-src');m.alt=this.getAttribute('data-alt');if(c)c.textContent=this.getAttribute('data-alt');});}})();</script>")
        if imgs[0][1]:
            cap = '<figcaption id="gcap">%s</figcaption>' % esc(imgs[0][1])
    cls = "g-main placeholder" if imgs[0][1] == PLACEHOLDER_ALT else "g-main"
    badges = "".join('<a class="badge" href="../index.html?category=%s">%s %s</a>' % (cid, icon(cid, 14), esc(CAT[cid]["name"])) for cid in l["categories"])
    tags = '<ul class="tags">' + "".join("<li>%s</li>" % esc(t) for t in l["tags"] + l["subcategories"]) + "</ul>"
    crumb = '<a href="../index.html">Home</a> &rsaquo; '
    if loc:
        crumb += '<a href="../%s/">%s</a> &rsaquo; ' % (loc["slug"], esc(loc["name"]))
    crumb += '<a href="../index.html?category=%s">%s</a> &rsaquo; <span>%s</span>' % (l["categories"][0], esc(cname), esc(l["name"]))
    mini = ('<a class="mini-logo" href="../index.html" aria-label="NRV Directory home"><svg viewBox="0 0 40 40" width="34" height="34" aria-hidden="true">'
            '<circle cx="20" cy="20" r="19" fill="#fbf7ec" stroke="#8a1f12" stroke-width="2"/><path d="M4 28 L12 17 L17 23 L24 13 L36 28 Z" fill="#3d5a3a"/>'
            '<path d="M3 29 C9 25 12 32 18 29 S28 26 37 30 L37 36 L3 36 Z" fill="#2f6f9f"/></svg><span>NRV Directory</span></a>')
    return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
%(robots)s<link rel="canonical" href="%(domain)s/listing/%(slug)s.html">
<meta property="og:type" content="website"><meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">%(ogimg)s
<link rel="stylesheet" href="../css/site.css"><link rel="stylesheet" href="../css/listing.css"><link rel="stylesheet" href="../css/listing-draft4.css">
<script type="application/ld+json">%(ld)s</script>
<script type="application/ld+json">%(bc)s</script>
</head>
<body class="listing vB">%(samplebar)s<header class="topbar">%(mini)s<nav class="crumbs" aria-label="Breadcrumb">%(crumb)s</nav></header>
<main class="wrap b-grid"><article class="paper">
<p class="eyebrow">%(sub)s</p><h1>%(name)s</h1><div class="badges">%(badges)s</div>
<figure class="%(cls)s"><img id="gmain" src="%(m0)s" alt="%(a0)s">%(cap)s</figure>
%(thumbs)s
<h2>About</h2><p class="lede">%(d)s</p><h2>Also listed as</h2>%(tags)s
</article>
<aside class="side paper"><h2>Details</h2>%(facts)s<p class="side-note">Have a photo of this business? It can be added later.</p></aside></main>
%(script)s<footer class="foot">%(foot)s</footer></body></html>
''' % dict(title=esc(title), desc=esc(desc), robots=robots_meta(), domain=DOMAIN, slug=esc(l["slug"]),
           ogimg=('<meta property="og:image" content="%s">' % abs_img) if abs_img else "",
           ld=json.dumps(jsonld(l, abs_img), indent=2), bc=json.dumps(breadcrumb(l), indent=2),
           samplebar='<div class="sample-bar">Sample listing for design testing. Not a real business.</div>' if not is_real(l) else "",
           mini=mini, crumb=crumb, sub=esc(sub), name=esc(l["name"]), badges=badges, cls=cls, m0=imgs[0][0], a0=esc(imgs[0][1]), cap=cap,
           thumbs=thumbs, d=esc(l["description"]), tags=tags, facts=facts_dl(l), script=script,
           foot=('Prototype with invented sample data. The listing image is the "NRV Business" placeholder until a real photo is added.' if not is_real(l)
                 else 'The listing image is the "NRV Business" placeholder until a photo is added.') + ' <a href="../about-the-data/">About the data</a>')


# ---------------------------------------------------------------- public data page
DATA_PAGE = "about-the-data"
DATA_CSV = "public-counts.csv"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def long_date(d):
    """'2026-12-14' -> 'December 14, 2026'; anything else is returned unchanged."""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", d or "")
    return "%s %d, %s" % (MONTHS[int(m.group(2)) - 1], int(m.group(3)), m.group(1)) if m else (d or "")


def write_data_page(data):
    """Writes about-the-data/index.html and about-the-data/public-counts.csv: counts of real public listings only.
    Unverified entries, notes, web_presence and sample listings are never counted or named here."""
    import csv
    import io
    cats = data["categories"]
    real = [l for l in data["listings"] if l.get("status") == "real"]
    locs = [loc for loc in LOCALITIES if any(l.get("county") == loc["county"] and l.get("state", "VA") == loc["state"] for l in real)]
    soon = [loc for loc in LOCALITIES if loc not in locs]

    def in_loc(l, loc):
        return l.get("county") == loc["county"] and l.get("state", "VA") == loc["state"]

    dates = [l.get("date_verified") for l in real if l.get("date_verified")]
    latest = max(dates) if dates else ""
    short = [loc["name"] for loc in locs]

    def table(head, rows, foot=None):
        h = '<div class="tscroll" tabindex="0"><table class="dtable"><thead><tr><th scope="col">%s</th>%s<th scope="col">Total</th></tr></thead><tbody>' % (
            esc(head), "".join('<th scope="col">%s</th>' % esc(x) for x in short))
        for label, cells, total, dot in rows:
            h += '<tr><th scope="row">%s%s</th>%s<td>%d</td></tr>' % (dot, esc(label), "".join("<td>%d</td>" % n for n in cells), total)
        h += "</tbody>"
        if foot:
            h += '<tfoot><tr><th scope="row">%s</th>%s<td>%d</td></tr></tfoot>' % (esc(foot[0]), "".join("<td>%d</td>" % n for n in foot[1]), foot[2])
        return h + "</table></div>"

    # top category x locality
    grid_rows, csv_rows = [], []
    for c in cats:
        cells = [sum(1 for l in real if in_loc(l, loc) and c["id"] in l.get("categories", [])) for loc in locs]
        grid_rows.append((c["name"], cells, sum(cells), icon(c["id"], 16) + " "))
        for loc, n in zip(locs, cells):
            csv_rows.append(["top category", c["name"], "", loc["full"], n])
    # totals count each listing once, even when it is listed under more than one top category
    col_tot = [sum(1 for l in real if in_loc(l, loc)) for loc in locs]
    grid = table("Top category", grid_rows, ("All listings (each counted once)", col_tot, sum(col_tot)))

    # per-category subcategory tables
    subs_html, subs_nav = [], []
    for c in cats:
        subs = list(c.get("subcategories", []))
        own = set(subs)
        if any(c["id"] in l.get("categories", []) and not any(x in own for x in (l.get("subcategories") or [])) for l in real):
            subs.append(None)   # listings in the category with none of its subcategories
        rows = []
        for sub in subs:
            def match(l, sub=sub):
                if c["id"] not in l.get("categories", []):
                    return False
                ls = l.get("subcategories") or []
                return (not any(x in own for x in ls)) if sub is None else (sub in ls)
            cells = [sum(1 for l in real if in_loc(l, loc) and match(l)) for loc in locs]
            label = sub if sub is not None else "(no subcategory)"
            rows.append((label, cells, sum(cells), ""))
            for loc, n in zip(locs, cells):
                csv_rows.append(["subcategory", c["name"], label, loc["full"], n])
        if not rows:
            continue
        subs_nav.append('<li><a href="#%s">%s</a></li>' % (c["id"], esc(c["name"])))
        subs_html.append('<h3 id="%s">%s%s</h3>%s' % (c["id"], icon(c["id"], 18), esc(c["name"]), table("Subcategory", rows)))

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["level", "top_category", "subcategory", "locality", "real_listings"])
    w.writerows(csv_rows)
    write("%s/%s" % (DATA_PAGE, DATA_CSV), buf.getvalue())

    soon_txt = ""
    if soon:
        names = [loc["full"] for loc in soon]
        soon_txt = "<p>%s: coming soon.</p>" % esc(", ".join(names[:-1]) + ("; and " if len(names) > 2 else " and " if len(names) > 1 else "") + names[-1])
    n_real = len(real)
    intro = ('<p>The tables on this page count the %d verified public listings in the directory, by category and by locality. '
             'A listing is counted once it has been checked against the business\'s own website or at least two independent public sources. '
             'The most recent verification date is %s.</p>'
             '<p>A listing that belongs to more than one top category is counted in each of them, so the category rows can add up to more than the total. The counts are not exhaustive. Businesses and places that have not yet been checked are not counted, so a low number can mean '
             'that checking is still in progress. The directory aims to keep these the most complete and accurate public listings available, '
             'and the tables are updated each time the site is rebuilt.</p>%s') % (n_real, esc(long_date(latest)), soon_txt)
    title = "About the Data: Listing Counts by Category and Locality | NRV Directory"
    meta = "Counts of verified public listings in the NRV Directory by category, subcategory, and locality, with the latest verification date and a CSV download."
    mini = ('<a class="mini-logo" href="../index.html" aria-label="NRV Directory home"><svg viewBox="0 0 40 40" width="34" height="34" aria-hidden="true">'
            '<circle cx="20" cy="20" r="19" fill="#fbf7ec" stroke="#8a1f12" stroke-width="2"/><path d="M4 28 L12 17 L17 23 L24 13 L36 28 Z" fill="#3d5a3a"/>'
            '<path d="M3 29 C9 25 12 32 18 29 S28 26 37 30 L37 36 L3 36 Z" fill="#2f6f9f"/></svg><span>NRV Directory</span></a>')
    page = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(meta)s">
%(robots)s<link rel="canonical" href="%(domain)s/%(page)s/">
<link rel="stylesheet" href="../css/site.css"><link rel="stylesheet" href="../css/listing.css"><link rel="stylesheet" href="../css/landing.css"><link rel="stylesheet" href="../css/data.css">
</head>
<body class="datapage"><header class="topbar">%(mini)s<nav class="crumbs" aria-label="Breadcrumb"><a href="../index.html">Home</a> &rsaquo; <span>About the data</span></nav></header>
<main class="wrap data">
<h1>About the data</h1>
<div class="intro">%(intro)s</div>
<p class="dl"><a class="btn" href="%(csv)s" download>Download the counts (CSV)</a></p>
<h2 class="sec">Listings by top category and locality</h2>
<p class="note">Verified public listings. Columns are localities; the last column is the total.</p>
%(grid)s
<h2 class="sec">Listings by subcategory and locality</h2>
<ul class="jump">%(nav)s</ul>
%(subs)s
</main>
<footer class="footband">%(locales)s<p>New River Directory, prototype. Not live. Photos from Wikimedia Commons are credited in <a href="../photo-credits.csv">photo-credits.csv</a>.</p><p class="data-link"><a href="../%(page)s/" aria-current="page">About the data</a></p></footer>
</body></html>
''' % dict(title=esc(title), meta=esc(meta), robots=robots_meta(), domain=DOMAIN, page=DATA_PAGE, mini=mini, intro=intro, csv=DATA_CSV,
           grid=grid, nav="".join(subs_nav), subs="\n".join(subs_html), locales=locales_nav("../"))
    write("%s/index.html" % DATA_PAGE, page)


# ---------------------------------------------------------------- main
def write_coverage(data):
    """Writes reports/coverage.csv and reports/coverage.md: counts by subcategory and locality, holes, and the
    unverified list. The reports folder is kept out of the sitemap and disallowed in robots.txt."""
    import csv
    import io
    cats = data["categories"]
    cat_name = dict((c["id"], c["name"]) for c in cats)
    locs = [(loc["county"], loc["state"], loc["full"]) for loc in LOCALITIES]
    NO_SUB = "(no subcategory)"

    def status(l):
        return l.get("status") or "sample"

    def in_loc(l, county, state):
        return l.get("county") == county and l.get("state", "VA") == state

    def has_sub(l, cid, sub):
        if cid not in l.get("categories", []):
            return False
        subs = l.get("subcategories") or []
        if sub == NO_SUB:
            own = set()
            for c in cats:
                if c["id"] == cid:
                    own.update(c.get("subcategories", []))
            return not any(x in own for x in subs)
        return sub in subs

    rows = []          # (top name, sub, locality label, real, unverified, sample, latest)
    sub_rows = {}      # (cid, sub) -> list of (label, real, unverified, sample)
    for c in cats:
        subs = list(c.get("subcategories", []))
        if any(has_sub(l, c["id"], NO_SUB) and status(l) != "unverified" for l in data["listings"]):
            subs.append(NO_SUB)
        for sub in subs:
            sub_rows[(c["id"], sub)] = []
            for county, state, label in locs:
                mine = [l for l in data["listings"] if in_loc(l, county, state) and has_sub(l, c["id"], sub)]
                n = dict((st, sum(1 for l in mine if status(l) == st)) for st in ("real", "unverified", "sample"))
                dates = [l.get("date_verified") for l in mine if status(l) == "real" and l.get("date_verified")]
                latest = max(dates) if dates else ""
                rows.append([c["name"], sub, label, n["real"], n["unverified"], n["sample"], latest])
                sub_rows[(c["id"], sub)].append((label, n["real"], n["unverified"], n["sample"]))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["top_category", "subcategory", "locality", "real", "unverified", "sample", "latest_date_verified"])
    w.writerows(rows)
    write("reports/coverage.csv", buf.getvalue())

    # top category x locality
    grid = {}
    for c in cats:
        for county, state, label in locs:
            mine = [l for l in data["listings"] if in_loc(l, county, state) and c["id"] in l.get("categories", [])]
            grid[(c["id"], label)] = tuple(sum(1 for l in mine if status(l) == st) for st in ("real", "unverified", "sample"))
    short = [county if county != "Radford" else "Radford city" for county, state, label in locs]
    out = ["# Coverage report", "",
           "Regenerated by `python3 tools/build_pages.py` from `data/sample-data.json`. Do not edit by hand.",
           "Counts are real / unverified unless a column says otherwise. Unverified entries are hidden on the site.", ""]
    tot = dict((st, sum(1 for l in data["listings"] if status(l) == st)) for st in ("real", "unverified", "sample"))
    out += ["Totals: %d real, %d unverified (hidden), %d sample." % (tot["real"], tot["unverified"], tot["sample"]), ""]
    out += ["## 1. Top category by locality (real/unverified)", "",
            "| Top category | " + " | ".join(short) + " | Total |",
            "|---|" + "---:|" * (len(short) + 1)]
    for c in cats:
        cells = ["%d/%d" % grid[(c["id"], label)][:2] for county, state, label in locs]
        r = sum(grid[(c["id"], label)][0] for county, state, label in locs)
        u = sum(grid[(c["id"], label)][1] for county, state, label in locs)
        out.append("| %s | %s | %d/%d |" % (c["name"], " | ".join(cells), r, u))
    cells = []
    for county, state, label in locs:
        mine = [l for l in data["listings"] if in_loc(l, county, state)]
        cells.append("%d/%d" % (sum(1 for l in mine if status(l) == "real"), sum(1 for l in mine if status(l) == "unverified")))
    out += ["| **All listings** | " + " | ".join("**%s**" % x for x in cells) + " | **%d/%d** |" % (tot["real"], tot["unverified"]), ""]

    # holes
    out += ["## 2. Holes", "", "### Top categories with 0 real listings in a locality", ""]
    for c in cats:
        miss = [label for county, state, label in locs if grid[(c["id"], label)][0] == 0]
        if miss:
            out.append("- %s: %s" % (c["name"], ", ".join(miss)))
    out += ["", "### Subcategories with 0 real listings in a locality", ""]
    for c in cats:
        for sub in [k[1] for k in sub_rows if k[0] == c["id"]]:
            miss = [x[0] for x in sub_rows[(c["id"], sub)] if x[1] == 0]
            if miss:
                where = "all 7 localities" if len(miss) == len(locs) else ", ".join(miss)
                out.append("- %s > %s: %s" % (c["name"], sub, where))
    out += ["", "### Still on sample data", ""]
    samples = sorted([l for l in data["listings"] if status(l) == "sample"], key=lambda l: (l.get("county", ""), l["name"].lower()))
    if not samples:
        out.append("- none")
    for county, state, label in locs:
        mine = [l for l in samples if in_loc(l, county, state)]
        if mine:
            out.append("- %s (%d): %s" % (label, len(mine), "; ".join(
                "%s [%s]" % (l["name"], ", ".join(cat_name.get(x, x) for x in l.get("categories", []))) for l in mine)))
    out.append("")

    # unverified
    hidden = [l for l in data["listings"] if status(l) == "unverified"]
    out += ["## 3. Unverified entries (hidden), by locality", "",
            "%d entries. Each note says why it is unverified and where it was seen." % len(hidden), ""]
    for county, state, label in locs:
        mine = sorted([l for l in hidden if in_loc(l, county, state)], key=lambda l: l["name"].lower())
        if not mine:
            continue
        out += ["### %s (%d)" % (label, len(mine)), ""]
        for l in mine:
            cats_txt = ", ".join(cat_name.get(x, x) for x in l.get("categories", []))
            subs_txt = ", ".join(l.get("subcategories") or [])
            out.append("- **%s** (%s%s, %s): %s" % (l["name"], cats_txt, " / " + subs_txt if subs_txt else "", l.get("town", ""),
                                                    (l.get("note") or "(no note)").replace("\n", " ")))
        out.append("")

    # web presence (real and unverified listings; sample data is invented and left out)
    WP = ["own_site", "chain", "social_only", "directory_only", "broken", "unknown"]
    real_unv = [l for l in data["listings"] if status(l) in ("real", "unverified")]
    out += ["## 4. Web presence", "",
            "`web_presence` is an internal field (never shown on the site): `own_site` = a working site of its own; `chain` = corporate or chain location page; "
            "`social_only` = Facebook or social media only; `directory_only` = known only from directories, lists or registries; `broken` = site dead, for sale, spam or not loading; "
            "`unknown`. Counts cover real and unverified listings; sample data is left out.", "",
            "| Locality | " + " | ".join(WP) + " | Total |", "|---|" + "---:|" * (len(WP) + 1)]
    for county, state, label in locs:
        mine = [l for l in real_unv if in_loc(l, county, state)]
        cnt = dict((k, sum(1 for l in mine if l.get("web_presence", "unknown") == k)) for k in WP)
        out.append("| %s | %s | %d |" % (label, " | ".join(str(cnt[k]) for k in WP), len(mine)))
    cnt = dict((k, sum(1 for l in real_unv if l.get("web_presence", "unknown") == k)) for k in WP)
    out += ["| **All** | " + " | ".join("**%d**" % cnt[k] for k in WP) + " | **%d** |" % len(real_unv), "",
            "### Pitch list: non-chain listings that are social_only, directory_only or broken", "",
            "Format: name (category / subcategory, town) [real or unverified] web presence: note.", ""]
    for county, state, label in locs:
        mine = sorted([l for l in real_unv if in_loc(l, county, state) and l.get("web_presence") in ("social_only", "directory_only", "broken")],
                      key=lambda l: (l.get("categories", [""])[0], l["name"].lower()))
        if not mine:
            continue
        out += ["#### %s (%d)" % (label, len(mine)), ""]
        for l in mine:
            subs_txt = ", ".join(l.get("subcategories") or [])
            out.append("- %s (%s%s, %s) [%s] %s%s" % (
                l["name"], cat_name.get(l["categories"][0], l["categories"][0]) if l.get("categories") else "", " / " + subs_txt if subs_txt else "",
                l.get("town", ""), status(l), l.get("web_presence"), (": " + l["web_presence_note"]) if l.get("web_presence_note") else ""))
        out.append("")
    write("reports/coverage.md", "\n".join(out))


def main():
    with open(os.path.join(ROOT, "data", "sample-data.json"), encoding="utf-8") as f:
        data = json.load(f)
    CAT.clear()
    for c in data["categories"]:
        CAT[c["id"]] = c
    # status "unverified" = kept in the data for Brian to check later, never shown on the site.
    # Change its status to "real" and rebuild to publish it.
    hidden = [l for l in data["listings"] if l.get("status") == "unverified"]
    listings = sorted([l for l in data["listings"] if l.get("status") != "unverified"], key=lambda l: l["name"].lower())
    zips = {}
    zp = os.path.join(ROOT, "data", "zips.json")
    if os.path.exists(zp):
        with open(zp, encoding="utf-8") as f:
            zips = json.load(f)
        # keep the browser copy of the ZIP table in step with data/zips.json
        write("data/zips.js", "window.NRV_ZIPS = " + json.dumps(zips) + ";\n")
    for l in listings:
        l.setdefault("state", "VA")
        # defaults so an entry promoted from "unverified" builds even if some fields are still missing
        for k, v in (("subcategories", []), ("tags", []), ("photos", []), ("description", ""), ("photo", PLACEHOLDER_THUMB),
                     ("schema_type", "LocalBusiness"), ("online_only", False), ("address", ""), ("phone", ""), ("website", ""),
                     ("hours_note", ""), ("source", ""), ("source_url", ""), ("date_verified", "")):
            l.setdefault(k, v if not isinstance(v, list) else list(v))
        if ("lat" not in l or "lon" not in l) and l.get("zip") in zips:   # fall back to the ZIP center point
            l["lat"], l["lon"] = zips[l["zip"]]["lat"], zips[l["zip"]]["lon"]
        if "lat" not in l or "lon" not in l:   # no usable ZIP: use the center of a ZIP named for the town
            for zc in sorted(zips):
                if zips[zc].get("town") and zips[zc]["town"] == l.get("town") and zips[zc].get("state", l.get("state", "VA")) == l.get("state", "VA"):
                    l["lat"], l["lon"] = zips[zc]["lat"], zips[zc]["lon"]
                    l.setdefault("zip", zc)
                    break

    write("index.html", landing_page(listings))
    urls = [DOMAIN + "/"]
    for loc in LOCALITIES:
        mine = [l for l in listings if l["county"] == loc["county"] and l["state"] == loc["state"]]
        write("%s/index.html" % loc["slug"], landing_page(mine, loc))
        urls.append("%s/%s/" % (DOMAIN, loc["slug"]))
        print("%-12s %2d listings" % (loc["slug"], len(mine)))
    for l in listings:
        write("listing/%s.html" % l["slug"], listing_page(l))
        urls.append("%s/listing/%s.html" % (DOMAIN, l["slug"]))
    write_data_page(data)
    urls.append("%s/%s/" % (DOMAIN, DATA_PAGE))
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join("  <url><loc>%s</loc></url>\n" % u for u in urls) + "</urlset>\n")
    write("robots.txt", "# Prototype with sample data: pages carry noindex. For launch, set NOINDEX = False in tools/build_pages.py and keep the line below.\n"
          "User-agent: *\nAllow: /\nDisallow: /reports/\nSitemap: %s/sitemap.xml\n" % DOMAIN)
    write_coverage(data)
    # the browser copy of the data leaves out unverified entries; data/sample-data.json keeps them
    public = dict(data)
    # web_presence and web_presence_note are internal (used by reports/coverage.md) and stay out of the browser copy
    public["listings"] = [dict((k, v) for k, v in l.items() if k not in ("web_presence", "web_presence_note"))
                          for l in data["listings"] if l.get("status") != "unverified"]
    write("data/sample-data.js", "window.NRV_DATA = " + json.dumps(public) + ";\n")
    # remove listing pages left over from entries that are now unverified or deleted
    keep = set(l["slug"] + ".html" for l in listings) | set(["pitch-a.html", "pitch-b.html", "pitch-c.html"])
    ldir = os.path.join(ROOT, "listing")
    for fn in sorted(os.listdir(ldir)):
        if fn.endswith(".html") and fn not in keep:
            os.remove(os.path.join(ldir, fn))
            print("removed stale listing/%s" % fn)
    print("Built index.html, %d county pages, %d listing pages, sitemap.xml (%d URLs). Hidden unverified entries: %d."
          % (len(LOCALITIES), len(listings), len(urls), len(hidden)))


if __name__ == "__main__":
    main()

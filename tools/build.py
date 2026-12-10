#!/usr/bin/env python3
"""Builds data files, listing pages, thumbnails and sitemap for the NRV Directory prototype.
Run from anywhere:  python3 tools/build.py
Uses only the standard library; Pillow is optional (thumbnails)."""
import json, os, re, html, zipfile, io
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN = "https://nrvdirectory.com"   # placeholder canonical host (not registered yet)
FEATURED = "sample-riverside-pottery-gallery"
TEMPLATE = "B"   # Brian chose design B (Dec 9)
PLACEHOLDER = "img/placeholder-nrv-business.svg"
PLACEHOLDER_THUMB = "img/placeholder-nrv-business-thumb.svg"
PLACEHOLDER_ALT = "NRV Business: no photo yet"
GALLERY_DEMO = ["pulaski-main","trail-morning","floyd-corn-crib","blacksburg-main","floyd-hills"]  # only for the pitch-b reference page

CATS = [
 ("food","Food & Drink","#b5532a",'<path d="M7 3v8M5 3v5a2 2 0 0 0 4 0V3M7 11v10M17 3c-2 2-3 5-3 8h3v10"/>',
  ["Restaurants","Cafes & coffee","Bakeries","Breweries, wineries & cideries","Bars","Food trucks"]),
 ("shopping","Shopping & Retail","#8a3f6b",'<path d="M5 8h14l-1 12H6L5 8zM9 8V6a3 3 0 0 1 6 0v2"/>',
  ["Downtown shops","Gifts & crafts","Antiques & thrift","Clothing","Books","Specialty stores"]),
 ("auto","Auto","#3b5a7a",'<path d="M3 15v-3l2-5h14l2 5v3M3 15h18M3 15v3h3v-3M18 15v3h3v-3"/><circle cx="7.5" cy="12.3" r=".8"/><circle cx="16.5" cy="12.3" r=".8"/>',
  ["Repair & service","Dealers","Auto parts","Tires","Towing","Car washes","Gas stations"]),
 ("home","Home, Building & Trades","#8a6a1f",'<path d="M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6"/>',
  ["Plumbing","Roofing","Electrical","HVAC","Carpentry & remodeling","Landscaping","Pest control"]),
 ("pro","Professional & Financial Services","#4a4a6a",'<path d="M4 8h16v11H4zM9 8V5h6v3M4 13h16"/>',
  ["Legal","Accounting & tax","Insurance","Real estate","Banks & credit unions","IT & web"]),
 ("health","Health & Wellness","#a23b4a",'<path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/>',
  ["Clinics & doctors","Dentists","Pharmacies","Mental health","Fitness","Salons & barbers"]),
 ("farms","Farms & Markets","#4f7a2f",'<path d="M12 21v-9M12 12c0-4 3-6 7-6 0 4-3 6-7 6zM12 15c0-3-2-5-6-5 0 3 2 5 6 5z"/>',
  ["Farmers markets","Farm stands","CSAs","Orchards","Meat & dairy","Nurseries"]),
 ("arts","Arts & Cultural Resources","#6e4a8a",'<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 1.5-2-.5-1 0-2 1.5-2h2a3 3 0 0 0 3-3c0-5-4-11-8-11z"/><circle cx="8" cy="11" r="1"/><circle cx="11" cy="7.5" r="1"/><circle cx="15.5" cy="8.5" r="1"/>',
  ["Visual artists & galleries","Craft makers","Musicians & bands","Theaters & venues","Museums","Libraries","Cultural centers & festivals"]),
 ("recreation","Recreation","#2f7a6a",'<path d="M3 20l6-10 4 6 3-4 5 8zM17 5a1.6 1.6 0 1 0 .01 0"/>',
  ["Parks","Trails","River & lake access","Campgrounds","Sports & recreation centers","Outfitters & rentals"]),
 ("lodging","Lodging & Visitor Services","#a3622f",'<path d="M3 18V7M3 14h18v4M21 14v-2a3 3 0 0 0-3-3h-7v5"/><circle cx="7" cy="11" r="1.4"/>',
  ["Hotels & motels","Cabins & rentals","Bed & breakfasts","Campgrounds (lodging)","Visitor centers"]),
 ("gov","Government Offices & Services","#44546a",'<path d="M3 9l9-5 9 5M5 9v9M9.5 9v9M14.5 9v9M19 9v9M3 20h18"/>',
  ["Town, county & city offices","Courts & clerks","DMV","Social services","Post offices","Emergency services"]),
 ("community","Community & Education","#7a5a3a",'<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.5 3-6 6-6s6 2.5 6 6M16 5.5a3 3 0 0 1 0 5.5M18 14c2 .8 3 3 3 6"/>',
  ["Nonprofits","Food pantries","Senior services","Churches & faith groups","Schools & colleges","Youth & family"]),
]
CAT = {c[0]: c for c in CATS}

TOWNS = {  # town: (zip, county)
 "Pearisburg":("24134","Giles"),"Narrows":("24124","Giles"),"Pembroke":("24136","Giles"),
 "Rich Creek":("24147","Giles"),"Ripplemead":("24150","Giles"),
 "Pulaski":("24301","Pulaski"),"Dublin":("24084","Pulaski"),
 "Blacksburg":("24060","Montgomery"),"Christiansburg":("24073","Montgomery"),
 "Radford":("24141","Radford"),"Floyd":("24091","Floyd"),
}
# name, categories, subcategory per category, tags, town, online, schema type, blurb
L = [
("Sample Plumbing Co.",["home"],["Plumbing"],["plumber","water heater","emergency repair"],"Pearisburg",0,"Plumber","Placeholder for a plumbing company: repairs, water heaters, and new installs."),
("Sample Roofing & Siding",["home"],["Roofing"],["metal roof","shingles","siding"],"Pulaski",0,"RoofingContractor","Placeholder for a roofing contractor working on homes and barns."),
("Sample Electric Service",["home"],["Electrical"],["wiring","generators","panel upgrades"],"Christiansburg",0,"Electrician","Placeholder for an electrician handling home wiring and panel upgrades."),
("Sample Heating & Cooling",["home"],["HVAC"],["furnace","heat pump","air conditioning"],"Blacksburg",0,"HVACBusiness","Placeholder for an HVAC installer and repair shop."),
("Sample Auto Repair",["auto"],["Repair & service"],["oil change","brakes","inspection"],"Narrows",0,"AutoRepair","Placeholder for a general auto repair garage with state inspections."),
("Sample Tire & Towing",["auto"],["Tires","Towing"],["flat repair","24-hour towing"],"Dublin",0,"TireShop","Placeholder for a tire shop that also runs a tow truck."),
("Sample Motors Used Cars",["auto"],["Dealers"],["used cars","trade-ins"],"Christiansburg",0,"AutoDealer","Placeholder for a small used-car lot."),
("Sample Car Wash & Detail",["auto"],["Car washes"],["detailing","self-serve bays"],"Radford",0,"AutoWash","Placeholder for a self-serve car wash with detailing."),
("Sample Cafe on Main",["food"],["Cafes & coffee"],["coffee","breakfast","pastries"],"Pearisburg",0,"CafeOrCoffeeShop","Placeholder for a downtown cafe serving breakfast and lunch."),
("Sample Smokehouse BBQ",["food"],["Restaurants"],["barbecue","takeout","catering"],"Pulaski",0,"Restaurant","Placeholder for a barbecue restaurant with takeout and catering."),
("Sample Brewing Co.",["food","arts"],["Breweries, wineries & cideries","Theaters & venues"],["craft beer","live music","taproom"],"Blacksburg",0,"Brewery","Placeholder for a brewery taproom that also hosts live music nights."),
("Sample Bakery",["food"],["Bakeries"],["bread","pies","wedding cakes"],"Floyd",0,"Bakery","Placeholder for a bakery selling bread, pies, and custom cakes."),
("Sample Food Truck",["food"],["Food trucks"],["tacos","festivals","events"],"Blacksburg",0,"FoodEstablishment","Placeholder for a food truck that moves between events."),
("Sample Books & Gifts",["shopping"],["Books","Gifts & crafts"],["new books","local authors","cards"],"Blacksburg",0,"BookStore","Placeholder for an independent bookstore with a local-authors shelf."),
("Sample Antiques & Thrift",["shopping"],["Antiques & thrift"],["furniture","vintage","consignment"],"Radford",0,"Store","Placeholder for an antiques and thrift shop."),
("Sample Outfitters",["shopping","recreation"],["Specialty stores","Outfitters & rentals"],["kayak rental","canoe","tubing","shuttle"],"Pembroke",0,"SportingGoodsStore","Placeholder for a river outfitter renting kayaks and tubes."),
("Sample Insurance Agency",["pro"],["Insurance"],["home","auto","farm policies"],"Christiansburg",0,"InsuranceAgency","Placeholder for a local insurance agency."),
("Sample Tax & Bookkeeping",["pro"],["Accounting & tax"],["tax returns","small business","payroll"],"Pearisburg",0,"AccountingService","Placeholder for a tax and bookkeeping office."),
("Sample Web Design Studio",["pro"],["IT & web"],["websites","small business","remote work"],"Blacksburg",1,"ProfessionalService","Placeholder for an online-only web designer who serves the whole region."),
("Sample Family Dentistry",["health"],["Dentists"],["cleanings","family dentist","emergency visits"],"Pulaski",0,"Dentist","Placeholder for a family dental office."),
("Sample Yoga & Fitness Studio",["health"],["Fitness"],["yoga","classes","strength training"],"Radford",0,"HealthClub","Placeholder for a yoga and fitness studio."),
("Sample Pharmacy",["health"],["Pharmacies"],["prescriptions","delivery","vaccines"],"Narrows",0,"Pharmacy","Placeholder for an independent pharmacy."),
("Sample Hilltop Farm Stand",["farms"],["Farm stands"],["vegetables","eggs","seasonal"],"Floyd",0,"LocalBusiness","Placeholder for a roadside farm stand."),
("Sample Valley Farmers Market",["farms"],["Farmers markets"],["Saturday market","produce","crafts"],"Blacksburg",0,"LocalBusiness","Placeholder for a weekly farmers market."),
("Sample Orchard & Cider",["farms","food"],["Orchards","Breweries, wineries & cideries"],["apples","cider","u-pick"],"Rich Creek",0,"LocalBusiness","Placeholder for an apple orchard with a cider tasting room."),
("Sample Riverside Pottery & Gallery",["arts","shopping"],["Craft makers","Visual artists & galleries","Gifts & crafts"],["pottery","ceramics","classes","local artists","gifts"],"Pulaski",0,"ArtGallery","Placeholder for a pottery studio and gallery with a small shop and weekend classes."),
("Sample Fiddle & Banjo (YouTube channel)",["arts"],["Musicians & bands"],["old-time","bluegrass","youtube","lessons"],"Floyd",1,"MusicGroup","Placeholder for a local musician who posts performances on a YouTube channel and has no storefront."),
("Sample Quilts (online shop)",["arts","shopping"],["Craft makers","Gifts & crafts"],["quilts","handmade","online shop"],"Pearisburg",1,"Organization","Placeholder for an online-only quilt maker selling through an online shop."),
("Sample Community Theater",["arts"],["Theaters & venues"],["plays","musicals","youth theater"],"Christiansburg",0,"PerformingArtsTheater","Placeholder for a community theater company."),
("Sample County Public Library",["arts","community"],["Libraries","Youth & family"],["books","computers","story time"],"Pearisburg",0,"Library","Placeholder for a public library branch."),
("Sample River Access & Trailhead",["recreation"],["River & lake access","Trails"],["boat launch","fishing","walking"],"Ripplemead",0,"Park","Placeholder for a river access point and trailhead."),
("Sample Lake State Park",["recreation","lodging"],["Parks","Campgrounds"],["swimming","camping","picnic shelters"],"Dublin",0,"Park","Placeholder for a lakeside park with campsites."),
("Sample Riverside Cabins",["lodging"],["Cabins & rentals"],["cabins","river view","weekly rentals"],"Pembroke",0,"LodgingBusiness","Placeholder for a cabin rental near the river."),
("Sample Inn Bed & Breakfast",["lodging"],["Bed & breakfasts"],["breakfast","historic house","weekends"],"Blacksburg",0,"BedAndBreakfast","Placeholder for a bed and breakfast."),
("Sample Town Hall",["gov"],["Town, county & city offices"],["utilities","permits","town council"],"Pearisburg",0,"GovernmentOffice","Placeholder for a town hall with utility billing and permits."),
("Sample County Clerk & Courts",["gov"],["Courts & clerks"],["records","marriage licenses","court"],"Pulaski",0,"Courthouse","Placeholder for a county clerk and courthouse."),
("Sample Post Office",["gov"],["Post offices"],["mail","passports","PO boxes"],"Radford",0,"PostOffice","Placeholder for a post office."),
("Sample Food Pantry",["community"],["Food pantries","Nonprofits"],["groceries","volunteer","donations"],"Christiansburg",0,"Organization","Placeholder for a nonprofit food pantry."),
("Sample Senior Center",["community"],["Senior services"],["meals","activities","transportation"],"Narrows",0,"LocalBusiness","Placeholder for a senior center."),
("Sample Community College Annex",["community"],["Schools & colleges"],["classes","workforce training","GED"],"Dublin",0,"School","Placeholder for a community college satellite location."),
]
PHOTO_BY_TOWN = {"Pearisburg":"pearisburg-wenonah","Narrows":"hero-new-river-trail","Pembroke":"trail-morning","Rich Creek":"floyd-hills",
 "Ripplemead":"trail-morning","Pulaski":"pulaski-main","Dublin":"claytor-lake","Blacksburg":"blacksburg-main","Christiansburg":"blacksburg-main",
 "Radford":"radford-ingleside","Floyd":"floyd-hills"}
PHOTO_ALT = {"pearisburg-wenonah":"U.S. Route 460 Business in Pearisburg","hero-new-river-trail":"New River Trail State Park from the air","trail-morning":"New River Trail State Park, mid-morning",
 "floyd-hills":"Rolling hills in Floyd County","pulaski-main":"Main Street in Pulaski","claytor-lake":"Claytor Lake State Park","blacksburg-main":"Main Street in Blacksburg",
 "radford-ingleside":"Ingleside, a historic house in Radford","floyd-corn-crib":"A corn crib in Floyd County"}
ZIPNAMES = {"24134":"Pearisburg","24124":"Narrows","24136":"Pembroke","24147":"Rich Creek","24150":"Ripplemead","24301":"Pulaski","24084":"Dublin",
 "24060":"Blacksburg","24061":"Blacksburg","24073":"Christiansburg","24141":"Radford","24142":"Radford","24091":"Floyd"}

def slugify(s): return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")
def esc(s): return html.escape(str(s), quote=True)

def load_zips():
    p = os.path.join(ROOT,"tools","2025_Gaz_zcta_national.txt")
    out = {}
    for i,l in enumerate(open(p,encoding="utf-8")):
        if i==0: continue
        f=[x.strip() for x in l.rstrip("\n").split("|")]
        z,lat,lon=f[0],float(f[-2]),float(f[-1])
        if z.startswith("24") and 36.75<=lat<=37.55 and -81.15<=lon<=-80.1:
            out[z]={"lat":round(lat,4),"lon":round(lon,4),"town":ZIPNAMES.get(z,"")}
    return out

def build_data(zips):
    listings=[]
    for n,(name,cats,subs,tags,town,online,stype,blurb) in enumerate(L,1):
        zipc,county=TOWNS[town]
        z=zips[zipc]
        jx=((n*37)%11-5)*0.004; jy=((n*53)%11-5)*0.004   # sample jitter; real entries are geocoded
        slug=slugify(name)
        photos=[]   # no real photos yet: the placeholder is shown
        l={"id":"SAMPLE-%04d"%n,"slug":slug,"name":name,"categories":cats,"subcategories":subs,"tags":tags,
           "address":("" if online else "%d Sample Street"%(100+n*7)),"town":town,"zip":zipc,"county":county,
           "lat":round(z["lat"]+jx,5),"lon":round(z["lon"]+jy,5),"online_only":bool(online),
           "phone":"(540) 555-%04d"%(100+n),"website":"https://example.com/"+slug,
           "hours_note":("Online; replies within a few days" if online else "Sample hours: Mon-Fri 9-5, Sat 9-1"),
           "description":blurb+" Every detail on this page is invented to test the layout.",
           "photos":photos,"photo":PLACEHOLDER_THUMB,"schema_type":stype,"source":"Invented sample data","date_verified":"2026-12-09","status":"sample"}
        listings.append(l)
    cats=[{"id":c[0],"name":c[1],"color":c[2],"icon":c[3],"subcategories":c[4]} for c in CATS]
    return {"_note":"SAMPLE DATA. Every listing is invented for design testing. Replace this file with real entries later.",
            "categories":cats,"listings":listings}

# ---------- listing pages ----------
LOGO_SMALL = '<a class="mini-logo" href="../index.html" aria-label="NRV Directory home"><svg viewBox="0 0 40 40" width="34" height="34" aria-hidden="true"><circle cx="20" cy="20" r="19" fill="#fbf7ec" stroke="#8a1f12" stroke-width="2"/><path d="M4 27l7-10 5 6 6-9 14 13" fill="none" stroke="#3d5a3a" stroke-width="2.4" stroke-linejoin="round"/><path d="M4 31c5-3 8 3 13 0s8-3 13 0 5 0 6-1" fill="none" stroke="#2f6f9f" stroke-width="2.2" stroke-linecap="round"/></svg><span>NRV Directory</span></a>'

def jsonld(l, abs_img):
    t = l["schema_type"]
    d = {"@context":"https://schema.org","@type":t,"name":l["name"],"description":l["description"],
         "url":"%s/listing/%s.html"%(DOMAIN,l["slug"])}
    if abs_img: d["image"]=abs_img
    if l["online_only"]:
        d["areaServed"]={"@type":"AdministrativeArea","name":"New River Valley, Virginia"}
        d["address"]={"@type":"PostalAddress","addressLocality":l["town"],"addressRegion":"VA","addressCountry":"US"}
        d["sameAs"]=[l["website"]]
    else:
        d["address"]={"@type":"PostalAddress","streetAddress":l["address"],"addressLocality":l["town"],"addressRegion":"VA","postalCode":l["zip"],"addressCountry":"US"}
        d["geo"]={"@type":"GeoCoordinates","latitude":l["lat"],"longitude":l["lon"]}
        d["telephone"]=l["phone"]
        d["sameAs"]=[l["website"]]
    return d

def breadcrumb(l):
    c=CAT[l["categories"][0]]
    return {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
      {"@type":"ListItem","position":1,"name":"NRV Directory","item":DOMAIN+"/"},
      {"@type":"ListItem","position":2,"name":c[1],"item":DOMAIN+"/?category="+c[0]},
      {"@type":"ListItem","position":3,"name":l["name"]}]}

def icon(cid, size=22):
    c=CAT[cid]
    return '<span class="cat-dot" style="background:%s"><svg viewBox="0 0 24 24" width="%d" height="%d" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg></span>'%(c[2],size,size,c[3])

def facts_dl(l):
    rows=[]
    if l["online_only"]:
        rows.append(("Where","Online. Serves the New River Valley (based in %s, %s County)"%(l["town"],l["county"])))
    else:
        rows.append(("Address","%s, %s, VA %s"%(l["address"],l["town"],l["zip"])))
        rows.append(("County",l["county"]+(" (city)" if l["county"]=="Radford" else " County")))
    rows.append(("Phone",l["phone"]))
    rows.append(("Website",'<a href="%s" rel="nofollow noopener">%s</a>'%(esc(l["website"]),esc(l["website"].replace("https://","")))))
    rows.append(("Hours",esc(l["hours_note"])))
    rows.append(("Last verified",esc(l["date_verified"])+" (sample)"))
    rows.append(("Source",esc(l["source"])))
    return '<dl class="facts">'+"".join('<dt>%s</dt><dd>%s</dd>'%(k,v if k=="Website" else esc(v) if k not in("Hours","Last verified","Source") else v) for k,v in rows)+'</dl>'

def cat_badges(l):
    return "".join('<a class="badge" href="../index.html?category=%s">%s %s</a>'%(cid,icon(cid,14),esc(CAT[cid][1])) for cid in l["categories"])

def tag_list(l):
    return '<ul class="tags">'+"".join('<li>%s</li>'%esc(t) for t in l["tags"]+l["subcategories"])+'</ul>'

GALLERY = [("pulaski-main","Placeholder photo: a downtown storefront"),("trail-morning","Placeholder photo: a trail by the river"),
           ("floyd-corn-crib","Placeholder photo: a rustic building"),("blacksburg-main","Placeholder photo: a main street"),("floyd-hills","Placeholder photo: rolling hills")]

def render(l, variant, title_suffix=""):
    name=l["name"]; sub=l["subcategories"][0]
    cname=CAT[l["categories"][0]][1]
    where = "online, serving the New River Valley" if l["online_only"] else "%s, %s County, Virginia"%(l["town"],l["county"])
    desc = "%s: %s listing in %s. Sample data for design testing."%(name,sub.lower(),where)
    abs_img = "" if not l.get("photos") else "%s/%s"%(DOMAIN,l["photos"][0])
    ld = json.dumps(jsonld(l,abs_img),indent=2)
    bc = json.dumps(breadcrumb(l),indent=2)
    slug = l["slug"] if not title_suffix else "pitch-"+variant.lower()
    head = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<meta name="robots" content="noindex"><!-- sample data: remove this line for real listings -->
<link rel="canonical" href="%(domain)s/listing/%(slug)s.html">
<meta property="og:type" content="website"><meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">%(ogimg)s
<link rel="stylesheet" href="../css/site.css"><link rel="stylesheet" href="../css/listing.css"><link rel="stylesheet" href="../css/listing-draft4.css">
<script type="application/ld+json">%(ld)s</script>
<script type="application/ld+json">%(bc)s</script>
</head>''' % dict(title=esc("%s | %s in %s, VA | NRV Directory"%(name,sub,l["town"] if not l["online_only"] else "the NRV")),desc=esc(desc),domain=DOMAIN,slug=slug,ogimg=('<meta property="og:image" content="%s">'%abs_img) if abs_img else "",ld=ld,bc=bc)
    top = '<body class="listing v%s"><div class="sample-bar">Sample listing for design testing. Not a real business.%s</div><header class="topbar">%s<nav class="crumbs" aria-label="Breadcrumb"><a href="../index.html">Home</a> &rsaquo; <a href="../index.html?category=%s">%s</a> &rsaquo; <span>%s</span></nav></header>'%(variant,
          (' <span class="pitch-tag">Design %s</span> <a href="../pitches.html">All three designs</a>'%variant) if title_suffix else "",LOGO_SMALL,l["categories"][0],esc(cname),esc(name))
    foot = '<footer class="foot">Prototype with invented sample data. The listing image is the "NRV Business" placeholder until a real photo is added.</footer></body></html>' if not title_suffix else '<footer class="foot">Prototype. Photos from Wikimedia Commons are credited in <a href="../photo-credits.csv">photo-credits.csv</a>. The photos on this page are stand-ins, not photos of the business.</footer></body></html>'
    if variant=="A":
        body = '''<section class="hero" style="background-image:url(../images/%(p)s.jpg)" role="img" aria-label="Placeholder photo: a downtown storefront"><div class="hero-shade"></div>
<div class="hero-text"><p class="eyebrow">%(sub)s</p><h1>%(name)s</h1><p class="where">%(where)s</p></div></section>
<main class="wrap"><article class="paper">
<div class="badges">%(badges)s</div>
<p class="lede">%(d)s</p>
%(facts)s
<h2>Also listed as</h2>%(tags)s
</article></main>''' % dict(p="pulaski-main" if title_suffix else l["photo"],sub=esc(sub),name=esc(name),where=esc(where),badges=cat_badges(l),d=esc(l["description"]),facts=facts_dl(l),tags=tag_list(l))
    elif variant=="B":
        if title_suffix:   # Draft 3 reference pitch keeps its Wikimedia stand-in gallery
            imgs = [("../images/%s.jpg" % p, "../images/%s-640.jpg" % p, "Placeholder photo: an NRV scene") for p in GALLERY_DEMO]
            side_note = "Photos are stand-ins. Owners could supply their own."
        else:
            imgs = [("../" + x, "../" + x, "") for x in l.get("photos", [])]
            if not imgs:
                imgs = [("../" + PLACEHOLDER, "../" + PLACEHOLDER, PLACEHOLDER_ALT)]
            side_note = "Have a photo of this business? It can be added later."
        many = len(imgs) > 1
        thumbs = ""
        if many:
            thumbs = '<div class="g-thumbs">' + "".join(
                '<button type="button" class="g-thumb%s" data-src="%s" data-alt="%s"><img src="%s" alt="%s" loading="lazy"></button>'
                % (" on" if i == 0 else "", a, esc(alt), t, esc(alt)) for i, (a, t, alt) in enumerate(imgs)) + '</div>'
        cap = ('<figcaption id="gcap">%s</figcaption>' % esc(imgs[0][2])) if (many and imgs[0][2]) else ''
        script = ""
        if many:
            script = ("<script>(function(){var m=document.getElementById('gmain'),c=document.getElementById('gcap');var bs=document.querySelectorAll('.g-thumb');"
                      "for(var i=0;i<bs.length;i++){bs[i].addEventListener('click',function(){for(var j=0;j<bs.length;j++)bs[j].classList.remove('on');this.classList.add('on');"
                      "m.src=this.getAttribute('data-src');m.alt=this.getAttribute('data-alt');if(c)c.textContent=this.getAttribute('data-alt');});}})();</script>")
        main_cls = "g-main placeholder" if imgs[0][2] == PLACEHOLDER_ALT else "g-main"
        body = '''<main class="wrap b-grid"><article class="paper">
<p class="eyebrow">%(sub)s</p><h1>%(name)s</h1><div class="badges">%(badges)s</div>
<figure class="%(mc)s"><img id="gmain" src="%(m0)s" alt="%(a0)s">%(cap)s</figure>
%(thumbs)s
<h2>About</h2><p class="lede">%(d)s</p><h2>Also listed as</h2>%(tags)s
</article>
<aside class="side paper"><h2>Details</h2>%(facts)s<p class="side-note">%(note)s</p></aside></main>
%(script)s''' % dict(sub=esc(sub), name=esc(name), badges=cat_badges(l), mc=main_cls, m0=imgs[0][0], a0=esc(imgs[0][2]), cap=cap,
                    thumbs=thumbs, d=esc(l["description"]), tags=tag_list(l), facts=facts_dl(l), note=side_note, script=script)
    else:
        strip="".join('<li><img src="../images/%s-640.jpg" alt="%s" loading="lazy"></li>'%(p,esc(a)) for p,a in GALLERY[:4])
        body = '''<main class="wrap narrow"><article class="paper compact">
<div class="c-head"><div><p class="eyebrow">%(sub)s</p><h1>%(name)s</h1><p class="where">%(where)s</p></div></div>
<ul class="strip">%(strip)s</ul>
<div class="badges">%(badges)s</div>
<p class="lede">%(d)s</p>
%(facts)s
%(tags)s
</article></main>''' % dict(sub=esc(sub),name=esc(name),where=esc(where),strip=strip,badges=cat_badges(l),d=esc(l["description"]),facts=facts_dl(l),tags=tag_list(l))
    return head+top+body+foot

def make_thumbs():
    try:
        from PIL import Image
    except Exception:
        print("Pillow missing; skipping thumbs"); return
    for f in os.listdir(os.path.join(ROOT,"images")):
        if f.endswith(".jpg") and not f.endswith("-640.jpg"):
            im=Image.open(os.path.join(ROOT,"images",f)).convert("RGB"); w=320; h=int(im.height*w/im.width)
            im.resize((w,h)).save(os.path.join(ROOT,"images","thumbs",f.replace(".jpg","-320.jpg")),quality=80)

def main():
    zips=load_zips(); data=build_data(zips)
    os.makedirs(os.path.join(ROOT,"data"),exist_ok=True)
    json.dump(data,open(os.path.join(ROOT,"data","sample-data.json"),"w"),indent=1)
    json.dump(zips,open(os.path.join(ROOT,"data","zips.json"),"w"),indent=0)
    # .js copies so index.html also works when opened from disk (file:// blocks fetch)
    open(os.path.join(ROOT,"data","sample-data.js"),"w").write("window.NRV_DATA = "+json.dumps(data)+";\n")
    open(os.path.join(ROOT,"data","zips.js"),"w").write("window.NRV_ZIPS = "+json.dumps(zips)+";\n")
    os.makedirs(os.path.join(ROOT,"listing"),exist_ok=True)
    feat=[x for x in data["listings"] if x["slug"]==FEATURED][0]
    for l in data["listings"]:
        open(os.path.join(ROOT,"listing",l["slug"]+".html"),"w").write(render(l,TEMPLATE))
    for v in "ABC":
        open(os.path.join(ROOT,"listing","pitch-%s.html"%v.lower()),"w").write(render(feat,v,"pitch"))
    urls=[DOMAIN+"/"]+["%s/listing/%s.html"%(DOMAIN,l["slug"]) for l in data["listings"]]
    open(os.path.join(ROOT,"sitemap.xml"),"w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"".join("  <url><loc>%s</loc></url>\n"%u for u in urls)+"</urlset>\n")
    open(os.path.join(ROOT,"robots.txt"),"w").write("# Prototype with sample data: pages carry noindex. For launch, remove noindex and keep the line below.\nUser-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n"%DOMAIN)
    make_thumbs()
    print("listings:",len(data["listings"]),"zips:",len(zips))
if __name__=="__main__": main()

#!/usr/bin/env python3
"""Dev tool: regenerates the SAMPLE DATA (data/*.json, data/*.js) and image thumbnails.
Needs tools/2025_Gaz_zcta_national.txt (Census ZCTA gazetteer, not in git). Brian does not need this once real data exists.
Pages are built separately by tools/build_pages.py.
Uses only the standard library; Pillow is optional (thumbnails)."""
import json, os, re, html, zipfile, io, sys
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
  ["Downtown shops","Malls & shopping centers","Gifts & crafts","Antiques & thrift","Clothing","Books","Specialty stores","Grocery stores","Hardware & home improvement", "Pawn shops", "Precious metals & coins"]),
 ("auto","Auto","#3b5a7a",'<path d="M3 15v-3l2-5h14l2 5v3M3 15h18M3 15v3h3v-3M18 15v3h3v-3"/><circle cx="7.5" cy="12.3" r=".8"/><circle cx="16.5" cy="12.3" r=".8"/>',
  ["Repair & service","Dealers","Auto parts","Tires","Towing","Car washes","Gas stations","Car rentals"]),
 ("home","Home, Building & Trades","#8a6a1f",'<path d="M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6"/>',
  ["Plumbing","Handyman","Roofing","Electrical","HVAC","Carpentry & remodeling","Landscaping","Tree service","Pest control"]),
 ("pro","Professional & Financial Services","#4a4a6a",'<path d="M4 8h16v11H4zM9 8V5h6v3M4 13h16"/>',
  ["Legal","Accounting & tax","Tax preparation","Insurance","Real estate","Banks","Credit unions","IT & web","Newspapers & media","Printing","Marketing & advertising","Graphic & logo design","Web design","Signs & promotional products","Business services & consulting","Staffing","Copy, print & shipping","Coworking spaces"]),
 ("health","Health & Wellness","#a23b4a",'<path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/>',
  ["Clinics & doctors","Dentists","Pharmacies","Mental health","Fitness","Salons & barbers", "Tattoo & piercing"]),
 ("farms","Farms & Markets","#4f7a2f",'<path d="M12 21v-9M12 12c0-4 3-6 7-6 0 4-3 6-7 6zM12 15c0-3-2-5-6-5 0 3 2 5 6 5z"/>',
  ["Farmers markets","Farm stands","CSAs","Orchards","Meat & dairy","Nurseries"]),
 ("arts","Arts & Cultural Resources","#6e4a8a",'<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 1.5-2-.5-1 0-2 1.5-2h2a3 3 0 0 0 3-3c0-5-4-11-8-11z"/><circle cx="8" cy="11" r="1"/><circle cx="11" cy="7.5" r="1"/><circle cx="15.5" cy="8.5" r="1"/>',
  ["Visual artists & galleries","Craft makers","Musicians & bands","Theaters & venues","Museums","Libraries","Cultural centers & festivals"]),
 ("recreation","Recreation","#2f7a6a",'<path d="M3 20l6-10 4 6 3-4 5 8zM17 5a1.6 1.6 0 1 0 .01 0"/>',
  ["Parks","Trails","River & lake access","Campgrounds","Sports & recreation centers","Outfitters & rentals"]),
 ("lodging","Lodging & Visitor Services","#a3622f",'<path d="M3 18V7M3 14h18v4M21 14v-2a3 3 0 0 0-3-3h-7v5"/><circle cx="7" cy="11" r="1.4"/>',
  ["Hotels & motels","Cabins & rentals","Bed & breakfasts","Campgrounds (lodging)","Visitor centers"]),
 ("gov","Government Offices & Services","#44546a",'<path d="M3 9l9-5 9 5M5 9v9M9.5 9v9M14.5 9v9M19 9v9M3 20h18"/>',
  ["Town, county & city offices","Courts & clerks","DMV","Social services","Health departments","Law enforcement","Post offices","Libraries","Emergency services"]),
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
 "Bluefield":("24701","Mercer"),"Princeton":("24740","Mercer"),"Athens":("24712","Mercer"),
 "Union":("24983","Monroe"),"Peterstown":("24963","Monroe"),"Lindside":("24951","Monroe"),
 "Tazewell":("24651","Tazewell"),"North Tazewell":("24630","Tazewell"),"Richlands":("24641","Tazewell"),
}
WV_COUNTIES = ("Mercer","Monroe")   # West Virginia; everything else is Virginia
def state_of(county): return "WV" if county in WV_COUNTIES else "VA"
def zip_state(z): return "WV" if (z[:3] in ("247","248","249") or z[:2]=="25") else "VA"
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
("Sample Downtown Diner",["food"],["Restaurants"],["breakfast","lunch","takeout"],"Princeton",0,"Restaurant","Placeholder for a downtown diner serving breakfast and lunch."),
("Sample Auto Glass & Repair",["auto"],["Repair & service"],["windshields","brakes","inspection"],"Bluefield",0,"AutoRepair","Placeholder for an auto glass and repair shop."),
("Sample Community Health Clinic",["health"],["Clinics & doctors"],["primary care","walk-ins","sliding scale"],"Bluefield",0,"MedicalClinic","Placeholder for a community health clinic."),
("Sample Campus Arts Series",["arts"],["Theaters & venues"],["concerts","plays","gallery"],"Athens",0,"PerformingArtsTheater","Placeholder for a campus performing arts series open to the public."),
("Sample Farm Stand & Creamery",["farms"],["Farm stands","Meat & dairy"],["milk","cheese","eggs"],"Union",0,"LocalBusiness","Placeholder for a farm stand with a small creamery."),
("Sample Hardware & Feed",["shopping"],["Specialty stores"],["hardware","animal feed","garden"],"Union",0,"HardwareStore","Placeholder for a hardware and feed store."),
("Sample Springs B&B",["lodging"],["Bed & breakfasts"],["breakfast","quiet","weekends"],"Lindside",0,"BedAndBreakfast","Placeholder for a country bed and breakfast."),
("Sample Main Street Diner",["food"],["Restaurants"],["breakfast","lunch","pie"],"Tazewell",0,"Restaurant","Placeholder for a small-town diner serving breakfast and lunch."),
("Sample Craft Gallery",["arts"],["Visual artists & galleries"],["pottery","paintings"],"North Tazewell",0,"ArtGallery","Placeholder for a local craft and art gallery."),
("Sample Family Clinic",["health"],["Clinics & doctors"],["primary care","walk-ins"],"Richlands",0,"MedicalClinic","Placeholder for a family health clinic."),
("Sample Town Library",["arts","community"],["Libraries","Youth & family"],["books","story time","computers"],"Peterstown",0,"Library","Placeholder for a small town library."),
]
PHOTO_BY_TOWN = {"Pearisburg":"pearisburg-wenonah","Narrows":"hero-new-river-trail","Pembroke":"trail-morning","Rich Creek":"floyd-hills",
 "Ripplemead":"trail-morning","Pulaski":"pulaski-main","Dublin":"claytor-lake","Blacksburg":"blacksburg-main","Christiansburg":"blacksburg-main",
 "Radford":"radford-ingleside","Floyd":"floyd-hills"}
PHOTO_ALT = {"pearisburg-wenonah":"U.S. Route 460 Business in Pearisburg","hero-new-river-trail":"New River Trail State Park from the air","trail-morning":"New River Trail State Park, mid-morning",
 "floyd-hills":"Rolling hills in Floyd County","pulaski-main":"Main Street in Pulaski","claytor-lake":"Claytor Lake State Park","blacksburg-main":"Main Street in Blacksburg",
 "radford-ingleside":"Ingleside, a historic house in Radford","floyd-corn-crib":"A corn crib in Floyd County"}
ZIPNAMES = {"24134":"Pearisburg","24124":"Narrows","24136":"Pembroke","24147":"Rich Creek","24150":"Ripplemead","24301":"Pulaski","24084":"Dublin",
 "24060":"Blacksburg","24061":"Blacksburg","24073":"Christiansburg","24141":"Radford","24142":"Radford","24091":"Floyd","24701":"Bluefield","24740":"Princeton","24712":"Athens","24983":"Union","24963":"Peterstown","24951":"Lindside","24715":"Bramwell","24724":"Freeman",
 "24605":"Bluefield, VA","24606":"Boissevain","24613":"Falls Mills","24630":"North Tazewell","24635":"Pocahontas","24651":"Tazewell","24641":"Richlands",
 "24609":"Cedar Bluff","24612":"Doran","24637":"Pounding Mill","24639":"Raven","24622":"Jewell Ridge","24602":"Bandy","24601":"Amonate",
 "24604":"Bishop","24377":"Tannersville","24316":"Broadford"}
# Tazewell County, VA reaches west of the gazetteer window below; these ZCTAs are in (or, for 24622 and 24639, partly in) the county
# (Census 2020 ZCTA-county relationship file; Raven and Jewell Ridge post offices are in Tazewell County although most of the ZCTA is in Buchanan)
TAZEWELL_ZIPS = ("24605","24606","24613","24630","24635","24651","24641","24609","24612","24637","24639","24622","24602","24601","24604","24377","24316")

def slugify(s): return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")
def esc(s): return html.escape(str(s), quote=True)

def load_zips():
    p = os.path.join(ROOT,"tools","2025_Gaz_zcta_national.txt")
    out = {}
    for i,l in enumerate(open(p,encoding="utf-8")):
        if i==0: continue
        f=[x.strip() for x in l.rstrip("\n").split("|")]
        z,lat,lon=f[0],float(f[-2]),float(f[-1])
        if z in TAZEWELL_ZIPS or (z[:2] in ("24","25") and 36.75<=lat<=37.6 and -81.5<=lon<=-80.1):
            out[z]={"lat":round(lat,4),"lon":round(lon,4),"town":ZIPNAMES.get(z,""),"state":zip_state(z)}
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
           "address":("" if online else "%d Sample Street"%(100+n*7)),"town":town,"zip":zipc,"county":county,"state":state_of(county),
           "lat":round(z["lat"]+jx,5),"lon":round(z["lon"]+jy,5),"online_only":bool(online),
           "phone":"(540) 555-%04d"%(100+n),"website":"https://example.com/"+slug,
           "hours_note":("Online; replies within a few days" if online else "Sample hours: Mon-Fri 9-5, Sat 9-1"),
           "description":blurb+" Every detail on this page is invented to test the layout.",
           "photos":photos,"photo":PLACEHOLDER_THUMB,"schema_type":stype,"source":"Invented sample data","web_presence":"unknown","web_presence_note":"Sample data (invented)","date_verified":"2026-12-09","status":"sample"}
        listings.append(l)
    cats=[{"id":c[0],"name":c[1],"color":c[2],"icon":c[3],"subcategories":c[4]} for c in CATS]
    return {"_note":"SAMPLE DATA. Every listing is invented for design testing. Replace this file with real entries later.",
            "categories":cats,"listings":listings}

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
    cur = os.path.join(ROOT,"data","sample-data.json")
    if os.path.exists(cur) and '"status": "real"' in open(cur,encoding="utf-8").read() and "--force" not in sys.argv:
        print("data/sample-data.json now contains real listings. Running this would replace them with sample data.")
        print("Nothing was changed. Use --force only if you really want to reset to sample data.")
        return
    zips=load_zips(); data=build_data(zips)
    os.makedirs(os.path.join(ROOT,"data"),exist_ok=True)
    json.dump(data,open(os.path.join(ROOT,"data","sample-data.json"),"w"),indent=1)
    json.dump(zips,open(os.path.join(ROOT,"data","zips.json"),"w"),indent=0)
    # .js copies so the pages also work when opened from disk (file:// blocks fetch)
    open(os.path.join(ROOT,"data","sample-data.js"),"w").write("window.NRV_DATA = "+json.dumps(data)+";\n")
    open(os.path.join(ROOT,"data","zips.js"),"w").write("window.NRV_ZIPS = "+json.dumps(zips)+";\n")
    make_thumbs()
    print("listings:",len(data["listings"]),"zips:",len(zips))
    print("Now run: python3 tools/build_pages.py")
if __name__=="__main__": main()

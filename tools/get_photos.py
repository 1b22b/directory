import json, urllib.request, urllib.parse, re, csv, time, html
UA={'User-Agent':'NRVDirectoryPrototype/0.1 (planning prototype)'}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
def api(**p):
    p['format']='json'
    return json.loads(get('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)))
P=[
('hero-new-river-trail','File:New River Trail Drone (1) - 53863366805.jpg'),
('claytor-lake','File:Claytor Lake State Park (10091708763).jpg'),
('floyd-hills','File:Hills of Floyd County VA USA.JPG'),
('blacksburg-main','File:Blacksburg Virginia Main Street.JPG'),
('radford-ingleside','File:Ingleside 1789 home of John Ingles in Radford Virginia.jpg'),
('trail-morning','File:New River Trail State Park (8005651991).jpg'),
('floyd-corn-crib','File:Corn crib - Floyd County, Virginia.jpg'),
('pearisburg-wenonah','File:2017-06-11 14 53 26 View east along U.S. Route 460 Business (Wenonah Avenue) between Hartley Way and Birchlawn Circle in Pearisburg, Giles County, Virginia.jpg'),
('pulaski-main','File:2017-06-13 10 11 06 View north along Virginia State Route 99 (Main Street) at Newbern Road in Pulaski, Pulaski County, Virginia.jpg'),
]
strip=lambda s: html.unescape(re.sub(r'<[^>]+>','',s)).strip()
rows=[]
for key,title in P:
    r=api(action='query',titles=title,prop='imageinfo',iiprop='url|extmetadata',iiurlwidth=1600)
    pg=list(r['query']['pages'].values())[0]; ii=pg['imageinfo'][0]; m=ii['extmetadata']
    open(f'../images/{key}.jpg','wb').write(get(ii['thumburl']))
    ii2=api(action='query',titles=title,prop='imageinfo',iiprop='url',iiurlwidth=640)
    t2=list(ii2['query']['pages'].values())[0]['imageinfo'][0]['thumburl']
    open(f'../images/{key}-640.jpg','wb').write(get(t2))
    rows.append([f'images/{key}.jpg (and {key}-640.jpg)',strip(m.get('Artist',{}).get('value','')),ii['descriptionurl'],m.get('LicenseShortName',{}).get('value',''),m.get('LicenseUrl',{}).get('value',''),'resized from original; used on the sample prototype only'])
    print(key,rows[-1][1:4]); time.sleep(1)
with open('../photo-credits.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['file','author','source_url','license','license_url','note']); w.writerows(rows)

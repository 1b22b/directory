import json, urllib.request, urllib.parse
UA={'User-Agent':'NRVDirectoryPrototype/0.1 (planning prototype; contact: owner of NewRiverGenealogy.org)'}
def api(**p):
    p['format']='json'
    u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p)
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30))
qs=['New River Trail State Park','Claytor Lake Virginia','Pearisburg Virginia','Giles County Virginia','Blacksburg Virginia Main Street','Radford Virginia','Floyd Virginia','Pulaski Virginia','Christiansburg Virginia','Cascades Giles County Virginia','New River Virginia','Mountain Lake Virginia']
seen={}
for q in qs:
    r=api(action='query',generator='search',gsrsearch=q+' filetype:bitmap',gsrnamespace=6,gsrlimit=12,prop='imageinfo',iiprop='url|extmetadata|size',iiurlwidth=1600)
    for pg in r.get('query',{}).get('pages',{}).values():
        ii=pg['imageinfo'][0]; m=ii['extmetadata']
        lic=m.get('LicenseShortName',{}).get('value','')
        if not any(k in lic for k in ['CC BY','CC0','Public domain','PD']): continue
        if ii['width']<1600 or ii['width']<ii['height']*1.2: continue
        seen[pg['title']]=(q,lic,ii['width'],ii['height'],m.get('Artist',{}).get('value','')[:90],m.get('ImageDescription',{}).get('value','')[:100])
for t,v in seen.items(): print(t,v)

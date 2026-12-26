// Run: node tools/test_zip.js   (checks zip sorting, the online checkbox, WV, and the built pages; run tools/build_pages.py first)
const fs=require('fs'),path=require('path'),assert=require('assert');
const root=path.join(__dirname,'..');
let data=JSON.parse(fs.readFileSync(path.join(root,"data/sample-data.json"))), zips=JSON.parse(fs.readFileSync(path.join(root,'data/zips.json')));
// the site searches data/sample-data.js (written by build_pages.py, with map positions filled in), so test that copy
const pubData=JSON.parse(fs.readFileSync(path.join(root,'data/sample-data.js'),'utf8').replace(/^window\.NRV_DATA = /,'').replace(/;\s*$/,''));
const allListings=data.listings; data=pubData; data.listings=pubData.listings.filter(l=>l.status!=="unverified");   // unverified entries are hidden on the site
const S=require(path.join(root,'js/search.js'));
let n=0; const ok=(c,m)=>{assert(c,m);n++;console.log('PASS',m);};
// 1. sorted by distance for several zips
['24134','24060','24091','24141','24301'].forEach(z=>{
  const r=S.search(data,zips,{zip:z,radius:0,category:'',q:'',includeOnline:false});
  const d=r.results.map(x=>x.distance);
  ok(d.every((v,i)=>i===0||v>=d[i-1]),'zip '+z+': all '+d.length+' results in non-decreasing distance; nearest = '+r.results[0].listing.name+' ('+d[0].toFixed(1)+' mi, '+r.results[0].listing.town+')');
});
// 2. nearest listing is in the same town as the zip
ok(S.search(data,zips,{zip:'24134',radius:0}).results[0].listing.town==='Pearisburg','24134 (Pearisburg) ranks a Pearisburg listing first');
ok(S.search(data,zips,{zip:'24060',radius:0}).results[0].listing.town==='Blacksburg','24060 (Blacksburg) ranks a Blacksburg listing first');
ok(S.search(data,zips,{zip:'24091',radius:0}).results[0].listing.town==='Floyd','24091 (Floyd) ranks a Floyd listing first');
// 3. known distance: Pearisburg centroid to Floyd centroid
const d=S.haversine(zips['24134'].lat,zips['24134'].lon,zips['24091'].lat,zips['24091'].lon);
ok(d>30&&d<40,'haversine Pearisburg ZIP to Floyd ZIP = '+d.toFixed(1)+' mi (expected about 34)');
// 4. radius filter
const r10=S.search(data,zips,{zip:'24134',radius:10,includeOnline:false});
ok(r10.results.every(x=>x.distance<=10),'10-mile radius returns only listings within 10 mi ('+r10.results.length+')');
// 5. category filter incl. multi-category
const arts=S.search(data,zips,{zip:'24134',radius:0,category:'arts'});
ok(arts.results.length>=6&&arts.results.every(x=>x.listing.categories.includes('arts')),'category filter arts: '+arts.results.length+' results');
const shop=S.search(data,zips,{radius:0,category:'shopping'}).results.map(x=>x.listing.slug);
// a real listing that is in two top categories must appear under both
const multi=data.listings.find(l=>l.categories.length>1);
const inCat=c=>S.search(data,zips,{radius:0,category:c}).results.some(x=>x.listing.slug===multi.slug);
ok(multi&&multi.categories.every(inCat),'multi-category listing ('+multi.slug+': '+multi.categories.join(', ')+') appears under each of its categories');
// 6. online checkbox
const off=S.search(data,zips,{zip:'24134',radius:10,includeOnline:false}), on=S.search(data,zips,{zip:'24134',radius:10,includeOnline:true});
const onlineSlugs=data.listings.filter(l=>l.online_only).map(l=>l.slug);   // online-only listings (none at present)
ok(!off.results.some(x=>x.beyond),'no listing beyond the 10-mile radius is shown when the "include online" box is unchecked');
ok(onlineSlugs.every(s=>on.results.some(x=>x.listing.slug===s))&&on.results.filter(x=>x.beyond).every(x=>x.listing.online_only),'every online-only listing ('+onlineSlugs.length+') is shown when "include online" is checked, and only online-only listings are flagged beyond the radius');
ok(on.results.length===off.results.length+on.outside&&on.outside===on.results.filter(x=>x.beyond).length&&(onlineSlugs.length===0||on.outside>=1),'checkbox adds only online listings ('+on.outside+')');
ok(!on.results.some(x=>!x.listing.online_only&&x.beyond),'checkbox never adds non-online listings beyond the radius');
// 7. keyword/tag search, unknown zip, no zip
ok(S.search(data,zips,{radius:0,q:'fishing'}).results.some(x=>x.listing.slug==='mill-creek-nature-park'),'tag keyword "fishing" finds a park tagged fishing');
ok(S.search(data,zips,{zip:'99999',radius:0}).error==='unknown-zip','unknown ZIP reports an error');
const nz=S.search(data,zips,{radius:0}).results.map(x=>x.listing.name); ok(JSON.stringify(nz)===JSON.stringify(nz.slice().sort()),'no ZIP: sorted by name');
// 8. West Virginia (Mercer, Monroe) and the state field
ok(data.listings.every(l=>l.state==='VA'||l.state==='WV'),'every listing has a state (VA or WV)');
ok(data.listings.every(l=>(l.county==='Mercer'||l.county==='Monroe'||l.county==='Summers')===(l.state==='WV')),'Mercer, Monroe, and Summers listings are WV, all others VA');
['24701','24740','24712','24983','24963','24951'].forEach(z=>ok(zips[z]&&zips[z].state==='WV','ZIP '+z+' ('+zips[z].town+') has a centroid and state WV'));
ok(S.search(data,zips,{zip:'24701',radius:0}).results[0].listing.town==='Bluefield','24701 (Bluefield, WV) ranks a Bluefield listing first');
ok(S.search(data,zips,{zip:'24983',radius:0}).results[0].listing.town==='Union','24983 (Union, WV) ranks a Union listing first');
const dwv=S.haversine(zips['24701'].lat,zips['24701'].lon,zips['24134'].lat,zips['24134'].lon);
ok(dwv>20&&dwv<30,'haversine Bluefield ZIP to Pearisburg ZIP = '+dwv.toFixed(1)+' mi (expected about 24)');
// 8b. Tazewell County, VA: ZIP table entries are Virginia, and its ZIPs rank Tazewell County listings first
['24605','24630','24641','24651','24609','24606','24635','24613'].forEach(z=>ok(zips[z]&&zips[z].state==='VA'&&zips[z].town,'ZIP '+z+' ('+(zips[z]&&zips[z].town)+') has a centroid, a town name, and state VA'));
ok(zips['24605'].lat>37.1&&zips['24605'].lat<37.4&&zips['24605'].town!==zips['24701'].town,'Bluefield, VA (24605) is kept apart from Bluefield, WV (24701)');
ok(zips['24715']&&zips['24715'].town==='Bramwell'&&zips['24724']&&zips['24724'].town==='Freeman'&&data.listings.filter(l=>l.town==='Bramwell').every(l=>l.zip==='24715'),'Bramwell listings use ZIP 24715 (24724 is Freeman)');
const tzTowns=data.listings.filter(l=>l.county==='Tazewell').map(l=>l.town);
ok(tzTowns.length>0&&S.search(data,zips,{zip:'24651',radius:0}).results[0].listing.county==='Tazewell','24651 (Tazewell, VA) ranks a Tazewell County listing first');
ok(S.search(data,zips,{zip:'24701',radius:0}).results[0].listing.county==='Mercer','24701 (Bluefield, WV) still ranks a Mercer County listing first');
// 8c. Bland County, VA: ZIP table entries are Virginia, and Bland ZIPs rank Bland County listings first
['24315','24314','24366','24318'].forEach(z=>ok(zips[z]&&zips[z].state==='VA'&&zips[z].town,'ZIP '+z+' ('+(zips[z]&&zips[z].town)+') has a centroid, a town name, and state VA'));
ok(zips['24315'].town==='Bland'&&zips['24314'].town==='Bastian'&&zips['24366'].town==='Rocky Gap'&&zips['24318'].town==='Ceres','Bland County ZIP towns are Bland, Bastian, Rocky Gap, and Ceres');
ok(data.listings.some(l=>l.county==='Bland'&&l.state==='VA'),'Bland County has listings');
ok(S.search(data,zips,{zip:'24315',radius:0}).results[0].listing.county==='Bland','24315 (Bland, VA) ranks a Bland County listing first');
ok(S.search(data,zips,{zip:'24314',radius:0}).results[0].listing.county==='Bland','24314 (Bastian, VA) ranks a Bland County listing first');
// 8d. Summers County, WV: ZIP table entries are West Virginia, and Summers ZIPs rank Summers County listings first
['25951','25979','24981','25969','24935','25978','25985','24962'].forEach(z=>ok(zips[z]&&zips[z].state==='WV'&&zips[z].town,'ZIP '+z+' ('+(zips[z]&&zips[z].town)+') has a centroid, a town name, and state WV'));
ok(zips['25951'].town==='Hinton'&&zips['25979'].town==='Pipestem'&&zips['24981'].town==='Talcott'&&zips['25969'].town==='Jumping Branch'&&zips['24935'].town==='Forest Hill'&&zips['25978'].town==='Nimitz'&&zips['25985'].town==='Sandstone'&&zips['24962'].town==='Pence Springs','Summers County ZIP towns are Hinton, Pipestem, Talcott, Jumping Branch, Forest Hill, Nimitz, Sandstone, and Pence Springs');
ok(data.listings.some(l=>l.county==='Summers'&&l.state==='WV'),'Summers County has listings');
ok(S.search(data,zips,{zip:'25951',radius:0}).results[0].listing.county==='Summers','25951 (Hinton, WV) ranks a Summers County listing first');
ok(S.search(data,zips,{zip:'25979',radius:0}).results[0].listing.county==='Summers','25979 (Pipestem, WV) ranks a Summers County listing first');
// 9. built pages: every county page lists only its own county's listings; sitemap covers all pages
const loc={giles:['Giles','VA'],pulaski:['Pulaski','VA'],montgomery:['Montgomery','VA'],floyd:['Floyd','VA'],radford:['Radford','VA'],tazewell:['Tazewell','VA'],bland:['Bland','VA'],'mercer-wv':['Mercer','WV'],'monroe-wv':['Monroe','WV'],'summers-wv':['Summers','WV']};
const sitemap=fs.readFileSync(path.join(root,'sitemap.xml'),'utf8');
Object.keys(loc).forEach(k=>{
  const page=fs.readFileSync(path.join(root,k,'index.html'),'utf8');
  const mine=data.listings.filter(l=>l.county===loc[k][0]&&l.state===loc[k][1]);
  ok(mine.length>0&&mine.every(l=>page.includes('id="'+l.slug+'"'))&&(page.match(/<li class="doc"/g)||[]).length===mine.length,k+' page pre-renders exactly its '+mine.length+' listings');
  ok(/<title>[^<]+<\/title>/.test(page)&&/<meta name="description" content="[^"]{40,}">/.test(page),k+' page has an SEO title and meta description');
  ok(sitemap.includes('/'+k+'/</loc>'),k+' is in sitemap.xml');
});
data.listings.forEach(l=>{ if(!sitemap.includes('/listing/'+l.slug+'.html')) throw new Error('missing from sitemap: '+l.slug); }); ok(true,'all '+data.listings.length+' listing pages are in sitemap.xml');
// 10. real data: Giles and Montgomery auto listings
const real=data.listings.filter(l=>l.status==='real');
ok(real.length>=26&&real.every(l=>(['Giles','Montgomery','Pulaski','Radford','Floyd','Tazewell','Bland'].includes(l.county)&&l.state==='VA')||(['Monroe','Mercer','Summers'].includes(l.county)&&l.state==='WV')),real.length+' real listings, all in Giles, Montgomery, Pulaski, Radford, Floyd, Tazewell, or Bland, VA, or Monroe, Mercer, or Summers, WV');
ok(new Set(data.listings.map(l=>l.id)).size===data.listings.length&&new Set(data.listings.map(l=>l.slug)).size===data.listings.length,'listing ids and slugs are unique');
ok(real.every(l=>l.source_url&&/^https?:\/\//.test(l.source_url)&&l.date_verified&&l.source),'every real listing has a source, source URL, and verified date');
ok(!data.listings.some(l=>l.status==='sample'&&(l.categories.includes('auto')||l.categories[0]==='food')&&(l.county==='Giles'||l.county==='Montgomery')),'no sample auto listings remain in Giles or Montgomery');
ok(!data.listings.some(l=>l.status==='sample'&&l.categories[0]==='food'&&['Giles','Montgomery','Pulaski','Radford'].includes(l.county)),'no sample food listings remain in Giles, Montgomery, Pulaski, or Radford');
const rf=c=>real.filter(l=>l.categories.includes('food')&&l.county===c).length; ok(rf('Giles')>=20&&rf('Montgomery')>=40,'real restaurant listings: '+rf('Giles')+' in Giles, '+rf('Montgomery')+' in Montgomery');
ok(data.listings.every(l=>l.status==='real'),'every public listing is marked real');
ok(!allListings.some(l=>l.status==='sample')&&!fs.readdirSync(path.join(root,'listing')).some(f=>f.startsWith('sample-')),'no sample listings remain in the data, and no sample listing pages remain');
real.forEach(l=>{ if(!fs.existsSync(path.join(root,'listing',l.slug+'.html'))) throw new Error('no page for '+l.slug); }); ok(true,'every real listing has a listing page');
// 11. private data stays out of the public repo: no unverified listings, no internal fields (note, web_presence, web_presence_note)
const PRIV=['note','web_presence','web_presence_note'];
const tracked=require('child_process').execSync('git ls-files -z',{cwd:root}).toString().split('\0').filter(Boolean);
const isText=f=>/\.(json|js|html|md|csv|txt|xml|py|svg|css)$/.test(f)||f==='.gitignore';
const readT=f=>fs.readFileSync(path.join(root,f),'utf8');
ok(allListings.every(l=>l.status==='real')&&!allListings.some(l=>String(l.id).startsWith('UNVERIFIED-')),'public data/sample-data.json has no unverified (or sample) listings: all '+allListings.length+' are real');
ok(allListings.every(l=>PRIV.every(k=>!(k in l))),'public data/sample-data.json has no web_presence, web_presence_note or note fields');
function listingHasPrivateField(text, file){
  let obj;
  try{
    if(file.endsWith('.js')){
      const i=text.indexOf('{');
      obj=JSON.parse(text.slice(i).replace(/;\s*$/,''));
    }else if(file.endsWith('.json')) obj=JSON.parse(text);
    else return /"(web_presence|web_presence_note|note)"\s*:/.test(text);
  }catch(e){ return /"(web_presence|web_presence_note|note)"\s*:/.test(text); }
  const listings=(obj&&obj.listings)||[];
  return listings.some(l=>PRIV.some(k=>Object.prototype.hasOwnProperty.call(l,k)));
}
const privLeak=tracked.filter(f=>/^data\//.test(f)&&isText(f)&&(listingHasPrivateField(readT(f),f)||/"status"\s*:\s*"unverified"/.test(readT(f))||/UNVERIFIED-/.test(readT(f))));
ok(privLeak.length===0,'no tracked file in data/ holds unverified listings, notes or web_presence'+(privLeak.length?': '+privLeak:''));
const unvLeak=tracked.filter(f=>isText(f)&&f!=="tools/test_zip.js"&&/UNVERIFIED-/.test(readT(f)));
ok(unvLeak.length===0,'no tracked file names a hidden listing id or carries an unverified status'+(unvLeak.length?': '+unvLeak:''));
const pub=fs.readFileSync(path.join(root,'data/sample-data.js'),'utf8');
ok(!/unverified/i.test(pub)&&!pub.includes('web_presence'),'data/sample-data.js has no unverified entries and no web_presence');
// 12. coverage report is rebuilt from public data only (no hidden counts, notes or web presence), and kept out of the sitemap
const cov=fs.readFileSync(path.join(root,'reports/coverage.csv'),'utf8').trim().split('\n');
ok(cov[0]==='top_category,subcategory,locality,real,latest_date_verified'&&cov.length>500,'reports/coverage.csv has the public header (no unverified/sample columns) and '+(cov.length-1)+' rows');
const md=fs.readFileSync(path.join(root,'reports/coverage.md'),'utf8');
const repLeak=tracked.filter(f=>/^reports\//.test(f)&&/unverified|web_presence|hidden|pitch list|UNVERIFIED-/i.test(readT(f)));
ok(md.includes('## 1. Top category by locality')&&md.includes('## 2. Holes')&&repLeak.length===0,'reports/coverage.md has the public parts and reports/ mentions no hidden listings, notes or web presence'+(repLeak.length?': '+repLeak:''));
ok(!sitemap.includes('/reports/')&&fs.readFileSync(path.join(root,'robots.txt'),'utf8').includes('Disallow: /reports/'),'reports/ is out of the sitemap and disallowed in robots.txt');
ok(!tracked.some(f=>/(^|\/)(private-data\.json|gro-48-.*|private_reports\.py)$/.test(f)),'no private store or GRO-48 report file is tracked');
// 13. search engines: indexing on, robots.txt allows crawling and names the sitemap, canonical/og URLs on https://nrvdirectory.com/
const robotsTxt=fs.readFileSync(path.join(root,'robots.txt'),'utf8');
ok(/NOINDEX = False/.test(fs.readFileSync(path.join(root,'tools/build_pages.py'),'utf8')),'NOINDEX is False in tools/build_pages.py');
const publicPages=['index.html','about-the-data/index.html'].concat(Object.keys(loc).map(k=>k+'/index.html')).concat(data.listings.map(l=>'listing/'+l.slug+'.html'));
const stillNoindex=publicPages.filter(f=>/noindex/i.test(readT(f)));
ok(stillNoindex.length===0,'none of the '+publicPages.length+' public pages carries noindex'+(stillNoindex.length?': '+stillNoindex.slice(0,5):''));
ok(/^User-agent: \*\s*$/m.test(robotsTxt)&&/^Allow: \/\s*$/m.test(robotsTxt)&&!/^Disallow: \/\s*$/m.test(robotsTxt)&&robotsTxt.includes('Sitemap: https://nrvdirectory.com/sitemap.xml'),'robots.txt allows crawling and points to https://nrvdirectory.com/sitemap.xml');
const locs=(sitemap.match(/<loc>([^<]+)<\/loc>/g)||[]).map(x=>x.slice(5,-6));
ok(locs.length>0&&locs.every(u=>u.startsWith('https://nrvdirectory.com/'))&&!locs.some(u=>/pitch/.test(u)),'all '+locs.length+' sitemap URLs use https://nrvdirectory.com/, and no pitch page is listed');
const badCanon=publicPages.filter(f=>{const h=readT(f);const m=h.match(/<link rel="canonical" href="([^"]*)">/);const o=h.match(/<meta property="og:url" content="([^"]*)">/);return !m||!m[1].startsWith('https://nrvdirectory.com/')||(o&&!o[1].startsWith('https://nrvdirectory.com/'));});
ok(badCanon.length===0,'every public page has a canonical URL on https://nrvdirectory.com/ (and og:url too where present)'+(badCanon.length?': '+badCanon.slice(0,5):''));
ok(['pitches.html','listing/pitch-a.html','listing/pitch-b.html','listing/pitch-c.html'].every(f=>readT(f).includes('noindex')),'the design pitch pages stay noindex');
const rootLinks=publicPages.filter(f=>/(href|src|action)="\//.test(readT(f).replace(/(href|src|action)="\/\//g,'')));
ok(rootLinks.length===0,'no public page uses a root-relative link that would break if the site were served from a subfolder'+(rootLinks.length?': '+rootLinks.slice(0,5):''));
// 14. public data page: real counts only, no unverified names, no web_presence; footer link on the pages; header tagline removed
const dp=fs.readFileSync(path.join(root,'about-the-data/index.html'),'utf8');
const dcsv=fs.readFileSync(path.join(root,'about-the-data/public-counts.csv'),'utf8');
const unvNames=allListings.filter(l=>l.status==='unverified');
const leaked=unvNames.filter(l=>dp.includes(l.name)||dp.includes(l.slug)||dcsv.includes(l.name));
ok(leaked.length===0,'data page and its CSV name none of the '+unvNames.length+' unverified entries');
ok(!dp.includes('web_presence')&&!dcsv.includes('web_presence')&&!/unverified/i.test(dp+dcsv)&&!/sample/i.test(dp.replace(/<meta name="robots"[^>]*>/,'').replace(/<!--[\s\S]*?-->/g,'')),'data page exposes no web_presence, no unverified entries, no sample counts');
const realN=allListings.filter(l=>l.status==='real').length;
const topRows=dcsv.trim().split('\n').slice(1).filter(r=>r.startsWith('top category,'));
ok(topRows.reduce((a,r)=>a+Number(r.split(',').pop()),0)>=realN&&dp.includes('<td>'+realN+'</td>'),'data CSV top-category counts cover the '+realN+' real listings (a listing can be in more than one category) and the page total equals '+realN);
ok(!dp.includes('noindex')&&sitemap.includes('/about-the-data/</loc>'),'data page is indexable and is in sitemap.xml');
ok(['index.html','giles/index.html','listing/'+allListings.find(l=>l.status==='real').slug+'.html'].every(f=>fs.readFileSync(path.join(root,f),'utf8').includes('href="../about-the-data/"')||fs.readFileSync(path.join(root,f),'utf8').includes('href="about-the-data/"')),'footer link to the data page is on the home, county and listing pages');
ok(!fs.readFileSync(path.join(root,'index.html'),'utf8').includes('class="tag"')&&!fs.readFileSync(path.join(root,'giles/index.html'),'utf8').includes('class="tag"'),'header tagline/intro text is removed from the home and county pages');

// 15. permanently closed businesses page: public, indexable, in the sitemap, linked beside "About the data", and free of private fields
const closedPath=path.join(root,'closed/index.html');
ok(fs.existsSync(closedPath),'closed/index.html exists');
const cp=fs.existsSync(closedPath)?fs.readFileSync(closedPath,'utf8'):'';
const closedData=JSON.parse(fs.readFileSync(path.join(root,'data/closed-businesses.json'),'utf8'));
const closedList=closedData.businesses||[];
const CLOSED_OK=['name','former_names','town','county','state','address','category','summary','current_listing_slug','current_listing_name'];
ok(closedList.length>0&&closedList.every(b=>Object.keys(b).every(k=>CLOSED_OK.includes(k))),'data/closed-businesses.json has '+closedList.length+' entries with public fields only');
ok(!/"(note|web_presence|web_presence_note)"\s*:/.test(JSON.stringify(closedData))&&!/unverified/i.test(JSON.stringify(closedData)+cp),'closed businesses data and page have no note, web_presence, web_presence_note, or unverified text');
ok(cp.includes('<title>Permanently Closed Businesses — New River Directory</title>')&&cp.includes('<link rel="canonical" href="https://nrvdirectory.com/closed/">'),'closed page has the public title and canonical https://nrvdirectory.com/closed/');
ok(!cp.includes('noindex')&&sitemap.includes('<loc>https://nrvdirectory.com/closed/</loc>'),'closed page is indexable and is in sitemap.xml');
const expectLocs=1+Object.keys(loc).length+data.listings.length+2;
ok(locs.length===expectLocs,'sitemap.xml has '+locs.length+' URLs (home, '+Object.keys(loc).length+' counties, '+data.listings.length+' listings, about the data, closed businesses)');
const activeSlugs=new Set(data.listings.map(l=>l.slug));
const activeNames=new Set(data.listings.map(l=>String(l.name).toLowerCase()));
ok(closedList.every(b=>!activeNames.has(String(b.name).toLowerCase())),'no permanently closed entry is also an active listing name');
ok(closedList.every(b=>!b.current_listing_slug||(activeSlugs.has(b.current_listing_slug)&&cp.includes('../listing/'+b.current_listing_slug+'.html'))),'each current occupant named on the closed page is an active listing and is linked');
ok(closedList.every(b=>cp.includes(b.name.replace(/&/g,'&amp;').replace(/'/g,'&#x27;'))||cp.includes(b.name)),'closed page names all '+closedList.length+' closed businesses');
const footerPages=['index.html','about-the-data/index.html','closed/index.html'].concat(Object.keys(loc).map(k=>k+'/index.html')).concat(data.listings.map(l=>'listing/'+l.slug+'.html'));
const missingFooter=footerPages.filter(f=>{ const t=fs.readFileSync(path.join(root,f),'utf8'); return !t.includes('>About the data</a>')||!t.includes('>Permanently Closed Businesses</a>'); });
ok(missingFooter.length===0,'footer links to About the data and Permanently Closed Businesses are on all '+footerPages.length+' generated pages'+(missingFooter.length?': '+missingFooter.slice(0,5):''));
ok(fs.readFileSync(path.join(root,'index.html'),'utf8').includes('href="closed/">Permanently Closed Businesses</a>')&&fs.readFileSync(path.join(root,'giles/index.html'),'utf8').includes('href="../closed/">Permanently Closed Businesses</a>')&&fs.readFileSync(path.join(root,'listing/'+data.listings[0].slug+'.html'),'utf8').includes('href="../closed/">Permanently Closed Businesses</a>')&&cp.includes('href="../closed/" aria-current="page">Permanently Closed Businesses</a>'),'closed-page footer links use the right relative path from the root, county, listing, and closed pages');
ok(!JSON.stringify(data).includes('closed-businesses')&&!fs.readFileSync(path.join(root,'data/sample-data.js'),'utf8').includes('closed-businesses'),'active listing data does not load the closed businesses file');
console.log('\nAll '+n+' checks passed.');

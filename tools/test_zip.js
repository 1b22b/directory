// Run: node tools/test_zip.js   (checks zip sorting and the online checkbox)
const fs=require('fs'),path=require('path'),assert=require('assert');
const root=path.join(__dirname,'..');
const data=JSON.parse(fs.readFileSync(path.join(root,'data/sample-data.json'))), zips=JSON.parse(fs.readFileSync(path.join(root,'data/zips.json')));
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
ok(shop.includes('sample-riverside-pottery-gallery')&&S.search(data,zips,{radius:0,category:'arts'}).results.some(x=>x.listing.slug==='sample-riverside-pottery-gallery'),'multi-category listing appears under both arts and shopping');
// 6. online checkbox
const off=S.search(data,zips,{zip:'24134',radius:10,includeOnline:false}), on=S.search(data,zips,{zip:'24134',radius:10,includeOnline:true});
const fiddle='sample-fiddle-banjo-youtube-channel';
ok(!off.results.some(x=>x.listing.slug===fiddle),'Floyd-based YouTube listing hidden from a 10-mile Pearisburg search when the box is unchecked');
ok(on.results.some(x=>x.listing.slug===fiddle&&x.beyond),'same listing shown (flagged beyond radius) when "include online" is checked');
ok(on.results.length===off.results.length+on.outside&&on.outside>=1,'checkbox adds only online listings ('+on.outside+')');
ok(!on.results.some(x=>!x.listing.online_only&&x.beyond),'checkbox never adds non-online listings beyond the radius');
// 7. keyword/tag search, unknown zip, no zip
ok(S.search(data,zips,{radius:0,q:'kayak'}).results.some(x=>x.listing.name==='Sample Outfitters'),'tag keyword "kayak" finds the outfitter');
ok(S.search(data,zips,{zip:'99999',radius:0}).error==='unknown-zip','unknown ZIP reports an error');
const nz=S.search(data,zips,{radius:0}).results.map(x=>x.listing.name); ok(JSON.stringify(nz)===JSON.stringify(nz.slice().sort()),'no ZIP: sorted by name');
console.log('\nAll '+n+' checks passed.');

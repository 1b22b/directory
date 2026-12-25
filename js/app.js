/* NRV Directory landing and county pages. Plain JavaScript, no libraries.
   Pages are pre-rendered by tools/build_pages.py; this script adds the live search on top.
   County pages set window.NRV_SCOPE = {county, state} so only that county's listings are searched. */
(function () {
  var base = window.NRV_BASE || '', scope = window.NRV_SCOPE || null;
  var data = window.NRV_DATA, zips = window.NRV_ZIPS;
  data = { categories: data.categories, listings: data.listings.filter(function (l) { return l.status !== 'unverified'; }) };
  if (scope) data = { categories: data.categories, listings: data.listings.filter(function (l) { return l.county === scope.county && l.state === scope.state; }) };
  var DEFAULT_RADIUS = scope ? '0' : '25';
  var CATS = {}; data.categories.forEach(function (c) { CATS[c.id] = c; });
  var $ = function (id) { return document.getElementById(id); };
  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function iconHtml(cid, size) {
    var c = CATS[cid];
    return '<span class="cat-dot" style="background:' + c.color + '"><svg viewBox="0 0 24 24" width="' + size + '" height="' + size + '" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + c.icon + '</svg></span>';
  }
  var state = { category: '', geo: null };
  function thumbSrc(l) { return base + (l.photo.indexOf('/') !== -1 ? l.photo : 'images/thumbs/' + l.photo + '-320.jpg'); }
  function countyLabel(l) { return (l.county === 'Radford' ? 'City of Radford' : l.county + ' County') + ', ' + (l.state || 'VA'); }

  /* ---- category tiles (pre-rendered in the HTML; bind clicks) ---- */
  var tiles = $('tiles');
  Array.prototype.forEach.call(tiles.querySelectorAll('.tile'), function (b) {
    if (b.disabled) return;
    var id = b.getAttribute('data-cat');
    b.addEventListener('click', function () { setCategory(state.category === id ? '' : id, true); });
  });
  var sel = $('category');
  sel.appendChild(new Option('All categories', ''));
  data.categories.forEach(function (c) { sel.appendChild(new Option(c.name, c.id)); });
  sel.addEventListener('change', function () { setCategory(sel.value, false); });
  function setCategory(id, scroll) {
    state.category = id; sel.value = id;
    Array.prototype.forEach.call(tiles.querySelectorAll('.tile'), function (t) { t.setAttribute('aria-pressed', t.getAttribute('data-cat') === id ? 'true' : 'false'); });
    render();
    if (scroll) $('search').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  /* ---- search + results ---- */
  function readOpts() {
    var zip = $('zip').value.replace(/\D/g, '').slice(0, 5);
    var o = { category: state.category, q: $('q').value, radius: parseInt($('radius').value, 10), includeOnline: $('online').checked };
    if (state.geo) { o.lat = state.geo.lat; o.lon = state.geo.lon; } else if (zip.length === 5) o.zip = zip;
    return { opts: o, zipTyped: zip };
  }
  function miles(d) { return d < 1 ? 'under 1 mi' : 'about ' + Math.round(d) + ' mi'; }
  var lastResult = [];
  function render() {
    var r = readOpts(), status = $('status'), list = $('results');
    status.className = 'status';
    if (r.zipTyped.length > 0 && r.zipTyped.length < 5 && !state.geo) { status.textContent = 'Enter all 5 digits of a ZIP code to sort by distance.'; }
    var res = NRVSearch.search(data, zips, r.opts);
    if (res.error === 'unknown-zip') {
      status.className = 'status warn';
      status.textContent = 'ZIP ' + r.zipTyped + ' is not in this prototype\u2019s New River Valley table. Showing listings by name.';
      var o2 = {}; for (var k in r.opts) o2[k] = r.opts[k]; delete o2.zip; res = NRVSearch.search(data, zips, o2);
    } else if (res.origin) {
      var rad = r.opts.radius ? ' within ' + r.opts.radius + ' miles of ' : ', nearest first, from ';
      status.textContent = res.results.length + ' listing' + (res.results.length === 1 ? '' : 's') + rad + res.origin.label + (r.opts.radius ? ', nearest first.' : '.') +
        (res.outside ? ' ' + res.outside + ' online listing' + (res.outside === 1 ? '' : 's') + ' shown regardless of distance.' : '');
    } else if (!(r.zipTyped.length > 0 && r.zipTyped.length < 5)) {
      status.textContent = res.results.length + ' listing' + (res.results.length === 1 ? '' : 's') + ', sorted by name. Enter a ZIP code to sort by distance.';
    }
    lastResult = res.results; list.innerHTML = '';
    if (!res.results.length) { list.appendChild(el('li', 'empty', 'No listings match. Try a larger distance or fewer keywords.')); return; }
    res.results.forEach(function (x) {
      var l = x.listing, c = CATS[l.categories[0]];
      var li = el('li', 'doc'); li.style.setProperty('--c', c.color); li.id = l.slug;
      var cats = l.categories.map(function (id) { return iconHtml(id, 12) + '<span>' + esc(CATS[id].name) + '</span>'; }).join(' ');
      var where = l.online_only ? '<span class="pill online">Online</span><span>Serves the area; based in ' + esc(l.town) + '</span>' : '<span>' + esc(l.county === 'Radford' && l.town === 'Radford' ? 'Radford, ' + (l.state || 'VA') : l.town + ', ' + countyLabel(l)) + '</span>';
      var dist = x.distance != null ? '<span class="dist">' + miles(x.distance) + (x.beyond ? ' (shown regardless of distance)' : '') + '</span>' : '';
      li.innerHTML = '<a class="th" href="' + base + 'listing/' + l.slug + '.html" tabindex="-1" aria-hidden="true"><img src="' + thumbSrc(l) + '" alt="" loading="lazy" decoding="async"></a>' +
        '<div class="bd"><h3><a href="' + base + 'listing/' + l.slug + '.html">' + esc(l.name) + '</a></h3>' +
        '<p class="meta">' + (l.status !== 'real' ? '<span class="pill">Sample</span>' : '') + where + dist + '</p>' +
        '<p class="meta">' + cats + '</p>' +
        '<p class="desc">' + esc((l.description || '').split('. ')[0].replace(/\.+$/, '')) + '.</p>' +
        '<ul class="tags">' + (l.tags || []).concat(l.subcategories || []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></div>';
      list.appendChild(li);
    });
  }

  ['zip', 'q'].forEach(function (id) { $(id).addEventListener('input', function () { if (id === 'zip') state.geo = null; render(); }); });
  $('hero-search').addEventListener('submit', function (e) { e.preventDefault(); render(); $('search').scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  $('radius').addEventListener('change', render); $('online').addEventListener('change', render);
  $('locate').addEventListener('click', function () {
    var s = $('status');
    if (!navigator.geolocation) { s.className = 'status warn'; s.textContent = 'This browser cannot share a location. Enter a ZIP code instead.'; return; }
    s.textContent = 'Asking the browser for your location\u2026';
    navigator.geolocation.getCurrentPosition(function (p) { state.geo = { lat: p.coords.latitude, lon: p.coords.longitude }; $('zip').value = ''; render(); },
      function () { s.className = 'status warn'; s.textContent = 'Location was not shared. Enter a ZIP code instead.'; }, { timeout: 8000 });
  });
  $('random').addEventListener('click', function () {
    if (!lastResult.length) return;
    var x = lastResult[Math.floor(Math.random() * lastResult.length)].listing, node = $(x.slug);
    if (node) { node.scrollIntoView({ behavior: 'smooth', block: 'center' }); node.style.outline = '3px solid #2f627f'; setTimeout(function () { node.style.outline = ''; }, 2500); }
  });
  $('reset').addEventListener('click', function () { $('zip').value = ''; $('q').value = ''; $('radius').value = DEFAULT_RADIUS; $('online').checked = false; state.geo = null; setCategory('', false); });

  /* ---- start-up: allow ?zip=24134&category=arts&q=pottery&radius=10&online=1 ---- */
  var qs = {}; (location.search || '').replace(/^\?/, '').split('&').forEach(function (p) { if (p) { var kv = p.split('='); qs[kv[0]] = decodeURIComponent((kv[1] || '').replace(/\+/g, ' ')); } });
  if (qs.zip) $('zip').value = qs.zip; if (qs.q) $('q').value = qs.q; if (qs.radius) $('radius').value = qs.radius; if (qs.online) $('online').checked = true;
  setCategory(CATS[qs.category] ? qs.category : '', false);
})();

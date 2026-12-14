/* Zip-code search logic: pure functions, no DOM. Works in the browser and in Node (tools/test_zip.js). */
(function (root) {
  var R_MILES = 3958.8;
  function rad(d) { return d * Math.PI / 180; }
  function haversine(lat1, lon1, lat2, lon2) {
    var dLat = rad(lat2 - lat1), dLon = rad(lon2 - lon1);
    var a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(rad(lat1)) * Math.cos(rad(lat2)) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
    return 2 * R_MILES * Math.asin(Math.min(1, Math.sqrt(a)));
  }
  function haystack(l) {
    return [l.name, l.town, l.county, l.description].concat(l.tags, l.subcategories).join(' ').toLowerCase();
  }
  /* opts: zip, lat, lon, radius (miles, 0 = any), category (id or ''), q (keywords), includeOnline (bool) */
  function search(data, zips, opts) {
    var origin = null, out = [];
    if (opts.lat != null && opts.lon != null) {
      origin = { lat: opts.lat, lon: opts.lon, label: 'your location' };
    } else if (opts.zip) {
      var z = zips[opts.zip];
      if (!z) return { error: 'unknown-zip', origin: null, results: [], outside: 0 };
      origin = { lat: z.lat, lon: z.lon, label: (z.town ? z.town + ' ' : '') + opts.zip };
    }
    var words = (opts.q || '').toLowerCase().split(/\s+/).filter(Boolean);
    var outside = 0;
    data.listings.forEach(function (l) {
      if (l.status === 'unverified') return;   // hidden until Brian marks it real
      if (opts.category && l.categories.indexOf(opts.category) < 0) return;
      if (words.length) { var h = haystack(l); for (var i = 0; i < words.length; i++) if (h.indexOf(words[i]) < 0) return; }
      var d = origin ? haversine(origin.lat, origin.lon, l.lat, l.lon) : null;
      var beyond = origin && opts.radius > 0 && d > opts.radius;
      if (beyond) {
        if (opts.includeOnline && l.online_only) outside++; else return;
      }
      out.push({ listing: l, distance: d, beyond: !!beyond });
    });
    out.sort(function (a, b) {
      if (origin && a.distance !== b.distance) return a.distance - b.distance;
      return a.listing.name < b.listing.name ? -1 : a.listing.name > b.listing.name ? 1 : 0;
    });
    return { origin: origin, results: out, outside: outside };
  }
  var api = { haversine: haversine, search: search };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.NRVSearch = api;
})(typeof window !== 'undefined' ? window : this);

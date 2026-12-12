#!/usr/bin/env node
// Builds the map data for the Christmas reel from the US Census boundaries in
// the us-atlas package: Texas and the Dallas–Fort Worth counties in kilometres
// around the shop, and the lower 48 states in an Albers projection.
//
//   npm i --no-save us-atlas@3.0.1 topojson-client@3.1.0 d3-geo@3.1.1
//   node scripts/xmas/make_map_data.mjs [out.json]

import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(path.join(process.cwd(), 'x.js'));
const topojson = require('topojson-client');
const d3 = await import(require.resolve('d3-geo'));
const atlas = JSON.parse(fs.readFileSync(require.resolve('us-atlas/counties-10m.json'), 'utf8'));
const out = process.argv[2] || 'assets/xmas/map.json';

// Shop: 803 Ave. H #304, Arlington, TX 76011 — north-east Arlington.
// Approximate point for a county-scale map (not a street map).
const SHOP = [-97.058, 32.752];
const LON0 = SHOP[0], LAT0 = SHOP[1];
const KX = 111.32 * Math.cos(LAT0 * Math.PI / 180), KY = 110.574;
const local = ([lon, lat]) => [+(((lon - LON0) * KX).toFixed(3)), +(((lat - LAT0) * KY).toFixed(3))];

const albers = d3.geoAlbers().scale(1).translate([0, 0]);          // lower-48 conic
const ALB = 10;                                                       // units per projected radian
const usp = (ll) => { const p = albers(ll); return [+(p[0] * ALB).toFixed(4), +(-p[1] * ALB).toFixed(4)]; };

function area(r) { let a = 0; for (let i = 0, n = r.length; i < n; i++) { const [x1, y1] = r[i], [x2, y2] = r[(i + 1) % n]; a += x1 * y2 - x2 * y1; } return a / 2; }
function thin(r, minD) {
  const o = [r[0]];
  for (let i = 1; i < r.length; i++) { const p = o[o.length - 1]; if (Math.hypot(r[i][0] - p[0], r[i][1] - p[1]) >= minD) o.push(r[i]); }
  if (o.length > 3 && Math.hypot(o[0][0] - o[o.length - 1][0], o[0][1] - o[o.length - 1][1]) < minD) o.pop();
  return o;
}
/** Outer rings and holes of a (Multi)Polygon, projected, thinned, tiny islands dropped. */
function rings(geom, proj, minD, minA) {
  const polys = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates;
  const res = [];
  for (const poly of polys) for (const ring of poly) {
    const r = thin(ring.map(proj), minD);
    if (r.length >= 4 && Math.abs(area(r)) >= minA) res.push(r);
  }
  return res;
}

const states = topojson.feature(atlas, atlas.objects.states).features;
const counties = topojson.feature(atlas, atlas.objects.counties).features;

const texas = states.find((f) => f.id === '48');
const DFW = { '48439': 'Tarrant', '48113': 'Dallas', '48121': 'Denton', '48085': 'Collin', '48251': 'Johnson', '48139': 'Ellis',
  '48367': 'Parker', '48497': 'Wise', '48397': 'Rockwall', '48257': 'Kaufman' };
const CITY = { 'FORT WORTH': [-97.3308, 32.7555], DALLAS: [-96.7970, 32.7767], ARLINGTON: [-97.1081, 32.7357], DENTON: [-97.1331, 33.2148] };
const DEST = { Seattle: [-122.3321, 47.6062], 'Los Angeles': [-118.2437, 34.0522], Denver: [-104.9903, 39.7392], Chicago: [-87.6298, 41.8781],
  'New York': [-74.0060, 40.7128], Miami: [-80.1918, 25.7617], Atlanta: [-84.3880, 33.7490], Phoenix: [-112.0740, 33.4484] };
const SKIP = new Set(['02', '15', '60', '66', '69', '72', '78']);

const data = {
  note: 'Census boundaries via us-atlas 3.0.1 (10m). Local units: km around the shop. US units: Albers x10.',
  shop: { lonlat: SHOP, local: [0, 0], us: usp(SHOP) },
  texas: rings(texas.geometry, local, 2.0, 40),
  counties: Object.fromEntries(counties.filter((f) => DFW[f.id]).map((f) => [DFW[f.id], rings(f.geometry, local, 0.25, 1)])),
  cities: Object.fromEntries(Object.entries(CITY).map(([k, v]) => [k, local(v)])),
  us: {
    states: states.filter((f) => !SKIP.has(f.id)).map((f) => ({ id: f.id, name: f.properties.name, rings: rings(f.geometry, usp, 0.004, 0.0004) })),
    dest: Object.fromEntries(Object.entries(DEST).map(([k, v]) => [k, usp(v)])),
  },
};
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, JSON.stringify(data));
const nPts = (rs) => rs.reduce((a, r) => a + r.length, 0);
console.log(`wrote ${out}: texas ${data.texas.length} rings/${nPts(data.texas)} pts, counties ${Object.keys(data.counties).length}, ` +
  `us states ${data.us.states.length} (${data.us.states.reduce((a, s) => a + nPts(s.rings), 0)} pts), ${(fs.statSync(out).size / 1024).toFixed(0)} KB`);
console.log('cities (km from shop):', JSON.stringify(data.cities), '| shop on US map:', JSON.stringify(data.shop.us));

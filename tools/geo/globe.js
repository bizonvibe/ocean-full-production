// node globe.js lon lat scale [cx cy] [extraJSON] → JSON путей для ортографической проекции
// extraJSON: {"имя": {"line": [[lon,lat],…]} | {"poly": […]} | {"pt": [lon,lat]} | {"circle": [lon,lat,градусы]}}
const d3 = Object.assign({}, require('d3-geo'));
const topojson = require('topojson-client');
const topo = require('world-atlas/countries-50m.json');
const land = topojson.feature(topo, topo.objects.land);
const [lon, lat, sc, cx, cy] = process.argv.slice(2, 7).map(Number);
const extra = process.argv[7] ? JSON.parse(process.argv[7]) : {};
const proj = d3.geoOrthographic().rotate([-lon, -lat]).scale(sc).translate([cx || 960, cy || 540]).clipAngle(90).precision(0.2);
const path = d3.geoPath(proj);
const MARI = [[146.5, 20], [147.6, 16.2], [147.4, 13.6], [145.6, 11.9], [142.2, 11.35], [139.8, 11.9], [138.5, 13]];
const TONGA = [[-172.6, -15.2], [-173.0, -17.5], [-173.5, -20], [-174.73, -23.26], [-175.7, -26.2], [-176.4, -29], [-177.1, -32]];
const pt = p => { const r = proj(p); const vis = d3.geoDistance(p, [lon, lat]) < Math.PI / 2; return vis ? r : null; };
const ex = {};
for (const [k, v] of Object.entries(extra)) {
  if (v.line) ex[k] = path({ type: 'LineString', coordinates: v.line });
  else if (v.poly) ex[k] = path({ type: 'Polygon', coordinates: [v.poly] });
  else if (v.pt) ex[k] = pt(v.pt);
  else if (v.circle) ex[k] = path(d3.geoCircle().center(v.circle.slice(0, 2)).radius(v.circle[2])());
}
console.log(JSON.stringify({ ...ex, land: path(land), grat: path(d3.geoGraticule10()), mari: path({ type: 'LineString', coordinates: MARI }), tonga: path({ type: 'LineString', coordinates: TONGA }),
  ch: pt([142.2, 11.35]), hz: pt([-174.73, -23.26]) }));

const fs=require('fs');
const r=p=>fs.readFileSync(p,'utf8');
const html=`<!DOCTYPE html><html><head><meta charset="utf-8"><style>body{margin:0;background:#000}</style></head><body><canvas id="c"></canvas>
<script>${r('node_modules/d3-array/dist/d3-array.min.js')}</script>
<script>${r('node_modules/d3-geo/dist/d3-geo.min.js')}</script>
<script>${r('node_modules/topojson-client/dist/topojson-client.min.js')}</script>
<script>const WORLD=${r('node_modules/world-atlas/countries-10m.json')};</script>
<script>${r('scene.js')}</script></body></html>`;
fs.writeFileSync('page.html',html);

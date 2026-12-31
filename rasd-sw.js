/* RASD optional offline shell. No live forecasts, GPS, radar or basemap tiles are cached here. */
'use strict';
const CACHE='rasd-shell-weather-plus-20261231-v5-full-area-layers';
const ROOT=new URL('./',self.location.href);
const FULL=p=>new URL(p,ROOT).href;
const ASSETS=['index.html','weather-plus.js','map-legend.js','weather-plus.css','vendor/d3.js','vendor/leaflet.js','vendor/leaflet.css','vendor/qrcode.js','vendor/images/marker-icon.png','vendor/images/marker-icon-2x.png','vendor/images/marker-shadow.png','vendor/images/layers.png','vendor/images/layers-2x.png'];
const SHELL=new Set(ASSETS.map(FULL));
self.addEventListener('install',e=>e.waitUntil((async()=>{const c=await caches.open(CACHE);await c.addAll(ASSETS.map(p=>new Request(FULL(p),{cache:'reload'})));await self.skipWaiting()})()));
self.addEventListener('activate',e=>e.waitUntil((async()=>{for(const k of await caches.keys())if(k.startsWith('rasd-shell-weather-plus-')&&k!==CACHE)await caches.delete(k);await self.clients.claim()})()));
self.addEventListener('fetch',e=>{
 const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==ROOT.origin||!u.pathname.startsWith(ROOT.pathname))return;
 // Restrict offline mode to this dashboard and versioned, local assets.
 if(r.mode==='navigate'&&(u.pathname===ROOT.pathname||u.pathname===new URL('index.html',ROOT).pathname)){
  e.respondWith((async()=>{try{const response=await fetch(r);if(response.ok)return response;throw Error('http')}catch(e){return (await caches.match(FULL('index.html'),{cacheName:CACHE}))||Response.error()}})());return;
 }
 if(SHELL.has(u.href)){e.respondWith((async()=>{const c=await caches.open(CACHE);return (await c.match(r))||fetch(r)})());}
});

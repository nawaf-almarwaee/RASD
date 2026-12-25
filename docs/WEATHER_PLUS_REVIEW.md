# RASD Weather Plus — review candidate
26 December 2026. Review branch only; no publication requested before approval.

- Mobile weather: condition/day/night background, favorites stored locally, Saudi location search, comparison of ECMWF/GFS/ICON hourly forecasts and a 24-hour rainfall range only when all three are available, official NCM warning portal link, opt-in forecast rain reminders while the page is open.
- No official warning feed is integrated or verified. The reminder is a forecast, not an official alert, and cannot be delivered reliably with the page closed. No live provider accuracy or guaranteed delivery is claimed.
- Performance: defer wide-area rainfall grid until the map is opened; reuse short-lived comparison cache. Offline: cache same-origin app shell and vendor dependencies after online visit; display available cached city forecast as stale, preserve favorites. No offline live weather, remote map tiles, radar or arbitrary GIS data guarantee.
- Vendor JS/CSS pinned to versions previously referenced by the app; license notices included.
- Existing scientific layers, methods, results and actual 151,077 km² pilot scope remain unchanged. Expanded target ~202,600 km² requires original geometry, alignment, reprocessing and independent validation; no synthetic boundaries or flood coordinates used.
- Browser fixture uses simulated provider responses, not real weather; validates mobile widths 360/390/430, weather cards, search, favorites, model comparison, reminder, NCM link, deferred grid, desktop layout and offline reload. Existing regression suites retained.
- Local reproduction: serve repository at localhost:8494, install Playwright/Chromium, run `node tests/weather-plus-browser.cjs`. Optional RASD_TEST_URL, PLAYWRIGHT_CHROME and RASD_SCREENSHOT environment variables.

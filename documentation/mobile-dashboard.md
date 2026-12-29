# Mobile dashboard

The dashboard supports narrow phone screens without making the whole page
scroll sideways. Wide stock and research tables scroll within their own panels;
the stock table keeps comparison controls and company names visible. Research
table scroll areas are labelled and keyboard accessible.

Phone inputs use 16px text to avoid the usual input-focus zoom on iOS. Sliders
have a 44px minimum height. Forecast curves and simulation histograms include
value sliders and text readings, so inspecting data does not depend on hover.
The exchange price chart supports taps and clamps the selected observation
to its available data. Plotly drag and scroll zoom are disabled so those charts
do not consume ordinary page-scrolling gestures.

The assistant remains within the phone width, allows room for its send button
and respects the bottom safe area. Opening a modal prevents the underlying
page from scrolling.

## Verification

Run `pnpm run verify` in `frontend/web` for TypeScript, frontend tests and the
production build. `scripts/check_mobile_browser.mjs` checks the built dashboard
with headless Chrome at 320, 390, 768 and 1366 pixels, including touch emulation
at the narrower widths. It requires Playwright and Chrome; `RR_PLAYWRIGHT_PATH`
can point to an existing Playwright installation.

Run the browser check only with a disposable source checkout served on
`http://127.0.0.1:5180`, because it creates synthetic test accounts. It checks
main routes, stock details, table scroll reachability, chart value controls,
navigation, assistant placement, dark mode, chart resizing and the expanded
supplier study. Results are in `mobile-browser-check.json`. Screenshots remain
under the ignored `.local` directory. These are browser-emulation checks, not
tests on physical phones or Safari.

## Updating the shared copy

The clean Cloudflare copy is isolated from the working project. After rebuilding
the frontend and committing source changes, run
`scripts/Share-RippleRisk.ps1 -Update` to update the public code while retaining
public accounts and its current active tunnel. Restarting the tunnel changes
its temporary link but retains the same accounts. Future cloud hosting can use
the same responsive frontend.

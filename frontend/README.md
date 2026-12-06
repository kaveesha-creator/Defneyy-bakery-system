# Defneyy Bakery - Frontend

Static HTML + Tailwind (CDN) + Font Awesome. No build step, no backend code.

## Run
Open `home.html` in a browser (or serve the folder: `python -m http.server 8000`, then visit http://localhost:8000/home.html). Internet is needed for the CDN styles/fonts.

## Pages
- `home.html` store front, login/sign-up modal (calls the existing `/api/auth/*` routes; admin role goes to the dashboard)
- `cake-catalogue-reference.html` catalogue with search and filters
- `cake-customization-ui.html?cake=<id>` customize + place order
- `order-tracking-reference.html?id=<orderId>` order progress from the shared store
- `admin-dashboard-reference.html` admin dashboard

## Shared code
- `js/script.js` one data layer (`Bakery.Store`: products, orders, inventory; `Bakery.AI`: client for the documented AI endpoints only)
- `css/style.css` shared design tokens/components (used by the dashboard)

## AI forecast
Disabled until you press Connect on the dashboard. Uses only `GET /`, `GET /forecast`, `POST /stock-analysis` from the AI README. Without it, forecast cells show placeholders.

Demo data (stock levels, optional demo orders) lives in localStorage and is replaced by backend data later.

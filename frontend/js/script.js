/* Defneyy Bakery - shared frontend data layer (browser only).
   One schema for products, orders and inventory. Demo persistence = localStorage; swap the
   read/write functions for backend calls later. Not secure storage: never keep passwords here. */
(() => {
  const K = { products: 'defneyy.products', orders: 'defneyy.orders', cart: 'defneyy.cart', ai: 'defneyy.ai' };
  const read = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v ?? d; } catch { return d; } };
  const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };

  // DEMO SEED DATA: names/prices match the catalogue; stock levels are placeholders until the backend supplies real ones.
  const SEED_PRODUCTS = [
    { id: 'chocolate',  name: 'Chocolate Cake',  category: 'bespoke', price: 3500, weightKg: 1.2, stock: 6 },
    { id: 'vanilla',    name: 'Vanilla Cake',    category: 'eggless', price: 3000, weightKg: 1.0, stock: 18 },
    { id: 'red-velvet', name: 'Red Velvet Cake', category: 'bespoke', price: 4000, weightKg: 1.4, stock: 9 },
    { id: 'fruit',      name: 'Fruit Cake',      category: 'eggless', price: 3800, weightKg: 1.3, stock: 40 }
  ];
  const STATUSES = ['Pending', 'Confirmed', 'In Preparation', 'Ready', 'Delivered'];

  /* Order shape (single structure used by checkout, tracking and admin):
     { orderId, createdAt, status, customer:{name,phone,address}, delivery:{date,time},
       payment:{method}, items:[{productId,productName,size,quantity,unitPrice,flavour,theme,frosting,colour,inscription}],
       totals:{subtotal,customizationFee,deliveryFee,total} } */
  const Store = {
    STATUSES,
    products() { let p = read(K.products, null); if (!Array.isArray(p) || !p.length) { p = SEED_PRODUCTS; write(K.products, p); } return p; },
    saveProducts(p) { write(K.products, p); },
    product(id) { return this.products().find(p => p.id === id); },
    orders() { return read(K.orders, []); },
    addOrder(o) { const all = this.orders(); all.unshift(o); write(K.orders, all); return o; },
    updateOrderStatus(id, status) {
      const all = this.orders(), o = all.find(x => x.orderId === id);
      if (!o || !STATUSES.includes(status)) return false; o.status = status; write(K.orders, all); return true;
    },
    cartCount() { return read(K.cart, []).reduce((n, i) => n + (Number(i.quantity) || 1), 0); },
    money: n => 'Rs. ' + Number(n || 0).toLocaleString('en-LK'),
    lowStockLimit: 10 // placeholder rule for the non-AI "low stock" badge; AI status (README rules) replaces it when connected
  };

  /* AI Inventory API client: ONLY the endpoints documented in the AI README. Disabled until you turn it on. */
  const AI = {
    cfg() { return Object.assign({ enabled: false, baseUrl: 'http://127.0.0.1:5001' }, read(K.ai, {})); },
    setCfg(c) { write(K.ai, Object.assign(this.cfg(), c)); },
    async _req(path, opts) {
      const r = await fetch(this.cfg().baseUrl + path, opts); const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.error || 'AI service error ' + r.status); return d;
    },
    health()   { return this._req('/'); },                                            // GET /
    products() { return this._req('/products'); },                                    // GET /products
    forecast(name, days = 7) { return this._req(`/forecast?product_name=${encodeURIComponent(name)}&days=${days}`); }, // GET /forecast
    stockAnalysis(items) { return this._req('/stock-analysis', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ items }) }); } // POST /stock-analysis
  };

  // One-time migration of the pre-existing page-specific keys into the shared orders list.
  function migrate() {
    const legacy = read('defneyyOrders', null); if (!legacy || read('defneyy.migrated', false)) return;
    legacy.forEach(o => {
      if (Store.orders().some(x => x.orderId === o.orderId)) return;
      const p = Store.products().find(x => x.name === o.cakeName);
      Store.addOrder({ orderId: o.orderId, createdAt: o.createdAt, status: o.status === 'Order Confirmed' ? 'Pending' : o.status,
        customer: { name: o.customerName, phone: o.customerPhone, address: o.customerAddress },
        delivery: { date: o.deliveryDate, time: o.deliveryTime }, payment: { method: o.paymentMethod },
        items: [{ productId: p ? p.id : '', productName: o.cakeName, size: o.size, quantity: 1, unitPrice: o.cakePrice, flavour: o.flavour, theme: o.theme, frosting: o.frosting, colour: o.colour, inscription: o.inscription }],
        totals: { subtotal: o.cakePrice, customizationFee: o.customizationFee, deliveryFee: o.deliveryFee, total: o.total } });
    });
    write('defneyy.migrated', true);
  }
  migrate();
  window.Bakery = { Store, AI };
  document.addEventListener('DOMContentLoaded', () => document.querySelectorAll('#cartCount').forEach(e => e.textContent = Store.cartCount()));
})();

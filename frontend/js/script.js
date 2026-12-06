/* Defneyy Bakery - shared frontend API & data layer.
   Connects to the Express + MongoDB backend using same-origin /api/* routes and httpOnly JWT cookies.
   Never stores passwords or permanent order records in localStorage. */
(() => {
  const API_BASE = location.protocol === 'file:' ? 'http://localhost:5001' : '';
  const CART_KEY = 'defneyy.cart';
  const STATUSES = ['Pending', 'Confirmed', 'In Preparation', 'Ready', 'Delivered'];

  const readCart = () => {
    try {
      const v = JSON.parse(localStorage.getItem(CART_KEY));
      return Array.isArray(v) ? v : [];
    } catch {
      return [];
    }
  };
  const writeCart = items => {
    try { localStorage.setItem(CART_KEY, JSON.stringify(items)); } catch {}
    updateCartBadges();
  };
  const clearCart = () => {
    try { localStorage.removeItem(CART_KEY); } catch {}
    updateCartBadges();
  };
  const updateCartBadges = () => {
    const count = readCart().reduce((n, i) => n + (Number(i.quantity) || 1), 0);
    document.querySelectorAll('#cartCount').forEach(el => { el.textContent = count; });
  };

  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));

  async function api(path, options = {}) {
    const opts = {
      credentials: 'include',
      ...options,
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...(options.headers || {})
      }
    };
    const res = await fetch(API_BASE + path, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.message || data.error || 'Request failed (' + res.status + ')');
      err.status = res.status;
      throw err;
    }
    return data;
  }

  // Visual metadata fallback matching the original catalogue/customization cards
  const PRODUCT_META = {
    chocolate: {
      badge: 'Best Seller',
      badgeIcon: 'fa-star',
      badgeBg: 'bg-[#EAD8B5] text-[#523A1B]',
      subtitle: 'Dark Ganache',
      tier: 'Signature Tier',
      tierTitle: 'Truffle & Ganache Chiffon',
      description: 'Belgian dark chocolate drip, glossy whipped ganache and hand-rolled truffles.',
      longDesc: 'Handcrafted with rich Belgian chocolate ganache, moist dark cocoa chiffon, and finished with delicate artisanal truffles. Tailor your celebration cake below.',
      tastingNotes: 'Intense 54% dark cocoa melt, silken ganache crumb, lightly sweetened velvet finish.',
      image: 'https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=600&q=80',
      searchTags: 'dark ganache birthday'
    },
    vanilla: {
      badge: 'Signature',
      badgeIcon: 'fa-certificate',
      badgeBg: 'bg-[#FAF2E6] text-[#634827]',
      subtitle: 'Madagascan',
      tier: 'Signature Tier',
      tierTitle: 'Vanilla Bean Mascarpone',
      description: 'Pure vanilla bean chiffon layered with whipped mascarpone and buttercream.',
      longDesc: 'Light and airy Madagascan vanilla bean sponge layered with silky whipped mascarpone and smooth buttercream. Tailor your celebration cake below.',
      tastingNotes: 'Fragrant vanilla pod infusion, cloud-soft sponge, balanced creamy sweetness.',
      image: 'https://images.pexels.com/photos/1721934/pexels-photo-1721934.jpeg',
      searchTags: 'madagascan vanilla buttercream eggless'
    },
    'red-velvet': {
      badge: 'Classic',
      badgeIcon: 'fa-cake-candles',
      badgeBg: 'bg-[#FAF2E6] text-[#634827]',
      subtitle: 'Cream Cheese',
      tier: 'Classic Collection',
      tierTitle: 'Crimson Buttermilk Velvet',
      description: 'Crimson buttermilk sponge with silky cream cheese frosting.',
      longDesc: 'Velvety crimson cocoa-buttermilk sponge paired with tangy whipped cream cheese frosting. Tailor your celebration cake below.',
      tastingNotes: 'Subtle cocoa richness, moist tender crumb, luscious cream cheese finish.',
      image: 'https://images.unsplash.com/photo-1586788680434-30d324b2d46f?auto=format&fit=crop&w=600&q=80',
      searchTags: 'cream cheese'
    },
    fruit: {
      badge: 'Fresh Seasonal',
      badgeIcon: 'fa-seedling',
      badgeBg: 'bg-[#FAF2E6] text-[#634827]',
      subtitle: 'Tropical Berry',
      tier: 'Seasonal Collection',
      tierTitle: 'Glazed Berry & Fresh Cream',
      description: 'Airy sponge topped with glazed seasonal berries, kiwi and fresh cream.',
      longDesc: 'Delicate sponge layered with freshly whipped cream and topped with glazed seasonal berries and tropical fruits. Tailor your celebration cake below.',
      tastingNotes: 'Bright fruity freshness, featherlight sponge, lightly sweetened dairy cream.',
      image: 'https://images.unsplash.com/photo-1606313564200-e75d5e30476c?auto=format&fit=crop&w=600&q=80',
      searchTags: 'tropical berry seasonal fruit'
    }
  };

  function productMeta(p) {
    const slug = typeof p === 'string' ? p : p?.id;
    const base = PRODUCT_META[slug] || {
      badge: (typeof p === 'object' && p?.category === 'eggless') ? 'Eggless' : 'Artisanal',
      badgeIcon: 'fa-cake-candles',
      badgeBg: 'bg-[#FAF2E6] text-[#634827]',
      subtitle: (typeof p === 'object' && p?.category) ? p.category : 'Special',
      tier: 'Artisanal Collection',
      tierTitle: (typeof p === 'object' && p?.name) || 'Handcrafted Cake',
      description: (typeof p === 'object' && p?.description) || 'Freshly handcrafted cake baked to order with premium ingredients.',
      longDesc: (typeof p === 'object' && p?.description) || 'Handcrafted with care using quality ingredients. Tailor your celebration cake below.',
      tastingNotes: 'Freshly baked crumb with balanced sweetness and signature Defneyy finish.',
      image: (typeof p === 'object' && p?.image) || 'https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=600&q=80',
      searchTags: ''
    };
    if (typeof p === 'object' && p) {
      return {
        ...base,
        description: p.description || base.description,
        image: p.image || base.image
      };
    }
    return base;
  }

  const Auth = {
    async me() {
      try {
        const d = await api('/api/auth/me');
        return d.user || null;
      } catch (e) {
        if (e.status === 401) return null;
        return null;
      }
    },
    login(email, password) {
      return api('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) });
    },
    register(payload) {
      return api('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) });
    },
    logout() {
      return api('/api/auth/logout', { method: 'POST' });
    },
    async initHeader() {
      const user = await this.me();
      if (!user) return null;
      const loginBtns = document.querySelectorAll('button[onclick*="openAuth(\'login\')"]');
      const signupBtns = document.querySelectorAll('button[onclick*="openAuth(\'signup\')"]');
      loginBtns.forEach(btn => {
        if (btn.querySelector('.fa-right-to-bracket')) {
          btn.innerHTML = `<i class="fa-solid fa-user-check mr-1 text-[#D68C45]"></i><span class="hidden sm:inline">${esc(user.name)}</span>`;
          btn.onclick = () => {
            if (user.role === 'admin') {
              location.href = 'admin-dashboard-reference.html';
            } else {
              location.href = 'order-tracking-reference.html';
            }
          };
          btn.title = user.role === 'admin' ? 'Go to Admin Dashboard' : 'View My Orders';
        } else if (btn.querySelector('.fa-user')) {
          btn.innerHTML = '<i class="fa-solid fa-right-from-bracket"></i>';
          btn.title = 'Logout';
          btn.onclick = async () => {
            await Auth.logout().catch(() => {});
            location.reload();
          };
        }
      });
      signupBtns.forEach(btn => {
        if (btn.closest('header')) {
          if (user.role === 'admin') {
            btn.innerHTML = '<i class="fa-solid fa-gauge-high mr-1"></i>Admin';
            btn.onclick = () => { location.href = 'admin-dashboard-reference.html'; };
          } else {
            btn.innerHTML = '<i class="fa-solid fa-right-from-bracket mr-1"></i>Logout';
            btn.onclick = async () => {
              await Auth.logout().catch(() => {});
              location.reload();
            };
          }
        }
      });
      return user;
    }
  };

  const Products = {
    list() { return api('/api/products'); },
    get(slug) { return api('/api/products/' + encodeURIComponent(slug)); },
    updateStock(slug, stock) {
      return api('/api/products/' + encodeURIComponent(slug) + '/stock', {
        method: 'PATCH',
        body: JSON.stringify({ stock })
      });
    },
    meta: productMeta
  };

  const Orders = {
    create(payload) {
      return api('/api/orders', { method: 'POST', body: JSON.stringify(payload) });
    },
    track(orderId) {
      return api('/api/orders/' + encodeURIComponent(orderId));
    },
    my() {
      return api('/api/orders/my');
    },
    list(params = {}) {
      const q = new URLSearchParams();
      if (params.status && params.status !== 'All') q.set('status', params.status);
      if (params.q) q.set('q', params.q);
      const qs = q.toString();
      return api('/api/orders' + (qs ? '?' + qs : ''));
    },
    updateStatus(orderId, status) {
      return api('/api/orders/' + encodeURIComponent(orderId) + '/status', {
        method: 'PATCH',
        body: JSON.stringify({ status })
      });
    }
  };

  const Admin = {
    stats() { return api('/api/admin/stats'); }
  };

  const AI = {
    forecast(name, days = 7) {
      return api('/api/ai/forecast?product_name=' + encodeURIComponent(name) + '&days=' + encodeURIComponent(days));
    },
    stockAnalysis(items) {
      return api('/api/ai/stock-analysis', { method: 'POST', body: JSON.stringify({ items }) });
    }
  };

  const Store = {
    STATUSES,
    cart: readCart,
    saveCart: writeCart,
    clearCart,
    cartCount: () => readCart().reduce((n, i) => n + (Number(i.quantity) || 1), 0),
    money: n => 'Rs. ' + Number(n || 0).toLocaleString('en-LK'),
    lowStockLimit: 10,
    esc
  };

  window.Bakery = { api, Auth, Products, Orders, Admin, AI, Store, esc };

  document.addEventListener('DOMContentLoaded', () => {
    updateCartBadges();
  });
})();

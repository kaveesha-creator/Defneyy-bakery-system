const router = require('express').Router();
const Product = require('../models/Product');
const { requireAdmin } = require('../middleware/auth');

const AI = process.env.AI_URL || 'http://127.0.0.1:5001';

async function callAI(path, options) {
  let r;
  try { r = await fetch(AI + path, options); }
  catch { const e = new Error('AI service is not running.'); e.status = 502; throw e; }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(data.error || 'AI service error'); e.status = r.status; throw e; }
  return data;
}
const fail = (res, e) => res.status(e.status || 500).json({ message: e.message });

router.get('/forecast', requireAdmin, async (req, res) => {
  try {
    const q = new URLSearchParams({ product_name: req.query.product_name || '', days: req.query.days || 7 });
    res.json(await callAI('/forecast?' + q));
  } catch (e) { fail(res, e); }
});

// Body optional: if no items sent, uses every product's current stock
router.post('/stock-analysis', requireAdmin, async (req, res) => {
  try {
    let items = req.body.items;
    if (!Array.isArray(items) || !items.length)
      items = (await Product.find()).map(p => ({ product_name: p.name, current_stock: p.stock }));
    res.json(await callAI('/stock-analysis', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ items })
    }));
  } catch (e) { fail(res, e); }
});

module.exports = router;

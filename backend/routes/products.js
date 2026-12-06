const router = require('express').Router();
const Product = require('../models/Product');
const ah = require('../utils/asyncHandler');
const { requireAdmin } = require('../middleware/auth');

// Frontend expects a plain object with id = slug
const toClient = p => ({ id: p.slug, name: p.name, description: p.description || '',
  category: p.category, price: p.price, weightKg: p.weightKg, image: p.image || '',
  stock: p.stock, isAvailable: p.isAvailable });

router.get('/', ah(async (req, res) => {
  res.json((await Product.find().sort('name')).map(toClient));
}));

router.get('/:id', ah(async (req, res) => {
  const p = await Product.findOne({ slug: req.params.id });
  if (!p) return res.status(404).json({ message: 'Product not found.' });
  res.json(toClient(p));
}));

router.patch('/:id/stock', requireAdmin, ah(async (req, res) => {
  const stock = Number(req.body.stock);
  if (!Number.isInteger(stock) || stock < 0 || stock > 100000)
    return res.status(400).json({ message: 'Stock must be a whole number between 0 and 100000.' });
  const p = await Product.findOneAndUpdate({ slug: req.params.id }, { stock, isAvailable: stock > 0 }, { new: true });
  if (!p) return res.status(404).json({ message: 'Product not found.' });
  res.json(toClient(p));
}));

module.exports = router;

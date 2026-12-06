const router = require('express').Router();
const Order = require('../models/Order');
const Product = require('../models/Product');
const ah = require('../utils/asyncHandler');
const { optionalAuth, requireAuth, requireAdmin } = require('../middleware/auth');
const { SIZE_PRICE, DELIVERY_FEE, flavourExtra, themeExtra } = require('../utils/pricing');

const STATUSES = ['Pending', 'Confirmed', 'In Preparation', 'Ready', 'Delivered'];
const PAYMENTS = ['Cash on Delivery', 'Card / Online Payment', 'Bank Transfer'];
const isStr = v => typeof v === 'string' && v.trim().length > 0;

const toClient = o => ({ orderId: o.orderId, createdAt: o.createdAt, status: o.status,
  customer: o.customer, delivery: o.delivery, payment: o.payment, items: o.items, totals: o.totals });

// Place order (guest or logged in)
router.post('/', optionalAuth, ah(async (req, res) => {
  const { customer, delivery, payment, items } = req.body || {};
  if (!isStr(customer?.name) || !isStr(customer?.phone) || !isStr(customer?.address) || !isStr(delivery?.date) || !isStr(delivery?.time))
    return res.status(400).json({ message: 'Customer details and delivery date/time are required.' });
  if (!/^\d{4}-\d{2}-\d{2}$/.test(delivery.date.trim()))
    return res.status(400).json({ message: 'Invalid delivery date format.' });
  if (!PAYMENTS.includes(payment?.method))
    return res.status(400).json({ message: 'Invalid payment method.' });
  if (!Array.isArray(items) || !items.length)
    return res.status(400).json({ message: 'Order must have at least one item.' });

  // 24-hour notice (dates only)
  const earliest = new Date(Date.now() + 24 * 3600 * 1000).toISOString().slice(0, 10);
  if (delivery.date.trim() < earliest)
    return res.status(400).json({ message: 'Delivery date must be at least 24 hours from now.' });

  let subtotal = 0, customizationFee = 0;
  const orderItems = [];
  for (const it of items) {
    if (!isStr(it?.productId))
      return res.status(400).json({ message: 'Invalid product ID.' });
    const product = await Product.findOne({ slug: it.productId.trim() });
    if (!product) return res.status(400).json({ message: 'Unknown product: ' + it.productId });
    const unitPrice = SIZE_PRICE[it.size];
    if (!unitPrice) return res.status(400).json({ message: 'Invalid cake size.' });
    const rawQty = Number(it.quantity ?? 1);
    if (!Number.isInteger(rawQty) || rawQty < 1 || rawQty > 50)
      return res.status(400).json({ message: 'Quantity must be a whole number between 1 and 50.' });
    const quantity = rawQty;
    const inscription = typeof it.inscription === 'string' ? it.inscription.trim().slice(0, 35) : '';
    subtotal += unitPrice * quantity;
    customizationFee += (flavourExtra(it.flavour) + themeExtra(it.theme)) * quantity;
    orderItems.push({ productId: product.slug, productName: product.name, size: it.size, quantity, unitPrice,
      flavour: typeof it.flavour === 'string' ? it.flavour.trim() : '',
      theme: typeof it.theme === 'string' ? it.theme.trim() : '',
      frosting: typeof it.frosting === 'string' ? it.frosting.trim() : '',
      colour: typeof it.colour === 'string' ? it.colour.trim() : '',
      inscription });
  }

  const order = await Order.create({
    orderId: 'DB' + Date.now() + Math.floor(Math.random() * 900 + 100),
    user: req.user?._id,
    customer: { name: customer.name.trim(), phone: customer.phone.trim(), address: customer.address.trim() },
    delivery: { date: delivery.date.trim(), time: delivery.time.trim() },
    payment: { method: payment.method },
    items: orderItems,
    totals: { subtotal, customizationFee, deliveryFee: DELIVERY_FEE,
              total: subtotal + customizationFee + DELIVERY_FEE }
  });
  res.status(201).json(toClient(order));
}));

// Logged-in customer: list their own orders
router.get('/my', requireAuth, ah(async (req, res) => {
  res.json((await Order.find({ user: req.user._id }).sort('-createdAt')).map(toClient));
}));

// Admin: list orders (?status=Pending&q=ali)
router.get('/', requireAdmin, ah(async (req, res) => {
  const filter = {};
  if (STATUSES.includes(req.query.status)) filter.status = req.query.status;
  if (req.query.q) {
    const rx = new RegExp(String(req.query.q).trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'i');
    filter.$or = [{ orderId: rx }, { 'customer.name': rx }];
  }
  res.json((await Order.find(filter).sort('-createdAt')).map(toClient));
}));

// Tracking page: admin, the owner, or a guest order (found by its orderId)
router.get('/:orderId', optionalAuth, ah(async (req, res) => {
  const o = await Order.findOne({ orderId: req.params.orderId });
  if (!o) return res.status(404).json({ message: 'Order not found.' });
  const isAdmin = req.user?.role === 'admin';
  const isOwner = o.user && req.user && String(o.user) === String(req.user._id);
  if (o.user && !isAdmin && !isOwner) return res.status(403).json({ message: 'Not your order.' });
  res.json(toClient(o));
}));

// Admin: change status
router.patch('/:orderId/status', requireAdmin, ah(async (req, res) => {
  if (!STATUSES.includes(req.body.status))
    return res.status(400).json({ message: 'Invalid status.' });
  const o = await Order.findOneAndUpdate({ orderId: req.params.orderId },
    { status: req.body.status }, { new: true });
  if (!o) return res.status(404).json({ message: 'Order not found.' });
  res.json(toClient(o));
}));

module.exports = router;

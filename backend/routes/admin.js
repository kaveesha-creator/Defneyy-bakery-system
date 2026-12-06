const router = require('express').Router();
const Order = require('../models/Order');
const Product = require('../models/Product');
const ah = require('../utils/asyncHandler');
const { requireAdmin } = require('../middleware/auth');

router.get('/stats', requireAdmin, ah(async (req, res) => {
  const startOfToday = new Date(); startOfToday.setHours(0, 0, 0, 0);
  const sum = async match => (await Order.aggregate([
    { $match: match }, { $group: { _id: null, t: { $sum: '$totals.total' } } }]))[0]?.t || 0;
  res.json({
    totalOrders: await Order.countDocuments(),
    pendingOrders: await Order.countDocuments({ status: 'Pending' }),
    inPreparation: await Order.countDocuments({ status: 'In Preparation' }),
    delivered: await Order.countDocuments({ status: 'Delivered' }),
    revenue: await sum({}),
    todaySales: await sum({ createdAt: { $gte: startOfToday } }),
    products: await Product.countDocuments(),
    revenueByProduct: await Order.revenueByProduct()
  });
}));

module.exports = router;

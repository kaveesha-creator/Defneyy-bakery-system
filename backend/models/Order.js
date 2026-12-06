const mongoose = require('mongoose');

const itemSchema = new mongoose.Schema({
  productId:   String,                                  // product slug
  productName: { type: String, required: true },
  size:        String,
  quantity:    { type: Number, default: 1, min: 1 },
  unitPrice:   { type: Number, required: true },
  flavour: String, theme: String, frosting: String, colour: String, inscription: String
}, { _id: false });

const orderSchema = new mongoose.Schema({
  orderId:  { type: String, required: true, unique: true },       // e.g. DB1733400000000123
  user:     { type: mongoose.Schema.Types.ObjectId, ref: 'User' }, // optional: guests can order
  status:   { type: String,
              enum: ['Pending', 'Confirmed', 'In Preparation', 'Ready', 'Delivered'],
              default: 'Pending' },
  customer: { name: String, phone: String, address: String },
  delivery: { date: String, time: String },
  payment:  { method: { type: String,
              enum: ['Cash on Delivery', 'Card / Online Payment', 'Bank Transfer'] } },
  items:    [itemSchema],
  totals:   { subtotal: Number, customizationFee: Number, deliveryFee: Number, total: Number }
}, { timestamps: true });

orderSchema.index({ status: 1 });
orderSchema.index({ createdAt: -1 });

// Revenue per product name (used by /api/admin/stats)
orderSchema.statics.revenueByProduct = function () {
  return this.aggregate([
    { $unwind: '$items' },
    { $group: { _id: '$items.productName',
                revenue: { $sum: { $multiply: ['$items.unitPrice', '$items.quantity'] } } } }
  ]);
};

// Units sold per day for one product
orderSchema.statics.dailySales = function (productName, fromDate) {
  return this.aggregate([
    { $match: { createdAt: { $gte: fromDate } } },
    { $unwind: '$items' },
    { $match: { 'items.productName': productName } },
    { $group: { _id: { $dateToString: { format: '%Y-%m-%d', date: '$createdAt' } },
                qty: { $sum: '$items.quantity' } } },
    { $sort: { _id: 1 } }
  ]);
};

module.exports = mongoose.model('Order', orderSchema);

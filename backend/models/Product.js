const mongoose = require('mongoose');

const productSchema = new mongoose.Schema({
  slug:        { type: String, required: true, unique: true },  // chocolate, vanilla, red-velvet, fruit (frontend "id")
  name:        { type: String, required: true, unique: true, trim: true }, // must match AI service names exactly
  description: { type: String, default: '' },
  category:    { type: String, enum: ['bespoke', 'eggless'], required: true },
  price:       { type: Number, required: true, min: 0 },
  weightKg:    { type: Number, min: 0 },
  image:       { type: String, default: '' },
  stock:       { type: Number, default: 0, min: 0, max: 100000 },
  isAvailable: { type: Boolean, default: true }
}, { timestamps: true });

module.exports = mongoose.model('Product', productSchema);

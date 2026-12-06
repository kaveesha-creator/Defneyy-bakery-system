require('dotenv').config();
const bcrypt = require('bcryptjs');
const connectDB = require('../config/db');
const Product = require('../models/Product');
const User = require('../models/User');

const products = [
  { slug: 'chocolate',  name: 'Chocolate Cake',  category: 'bespoke', price: 3500, weightKg: 1.2, stock: 6 },
  { slug: 'vanilla',    name: 'Vanilla Cake',    category: 'eggless', price: 3000, weightKg: 1.0, stock: 18 },
  { slug: 'red-velvet', name: 'Red Velvet Cake', category: 'bespoke', price: 4000, weightKg: 1.4, stock: 9 },
  { slug: 'fruit',      name: 'Fruit Cake',      category: 'eggless', price: 3800, weightKg: 1.3, stock: 40 }
];

(async () => {
  await connectDB();
  for (const p of products) {
    // match by name so old test products get a slug instead of duplicating; stock/price kept if already set
    await Product.updateOne({ name: p.name },
      { $set: { slug: p.slug, category: p.category, weightKg: p.weightKg },
        $setOnInsert: { price: p.price, stock: p.stock } },
      { upsert: true });
  }
  const email = process.env.ADMIN_EMAIL.toLowerCase();
  if (!(await User.findOne({ email }))) {
    await User.create({
      name: 'Admin', email, phone: '0000000000', role: 'admin',
      password: await bcrypt.hash(process.env.ADMIN_PASSWORD, 10)
    });
    console.log('Admin created');
  }
  console.log('Seed done');
  process.exit(0);
})();

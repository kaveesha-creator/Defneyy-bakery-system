const path = require('path');
require('dotenv').config({ path: path.join(__dirname, '.env') });
const express = require('express');
const cors = require('cors');
const cookieParser = require('cookie-parser');
const connectDB = require('./config/db');

const app = express();

app.use(express.json());
app.use(cookieParser());
app.use(cors({ origin: true, credentials: true }));

// Routes: the frontend calls /api/auth/*, /api/products, /api/orders, /api/admin, /api/ai
app.use('/api/auth', require('./routes/auth'));
app.use('/api/products', require('./routes/products'));
app.use('/api/orders', require('./routes/orders'));
app.use('/api/admin', require('./routes/admin'));
app.use('/api/ai', require('./routes/ai'));

// Serve the frontend from the same server -> '/api/...' is same-origin, cookies just work
app.use(express.static(path.join(__dirname, '..', 'frontend'), { index: 'home.html' }));

app.use('/api', (req, res) => res.status(404).json({ message: 'Route not found.' }));
app.use((err, req, res, next) => { console.error(err); res.status(500).json({ message: 'Server error.' }); });

const PORT = process.env.PORT || 5000;
connectDB().then(() => app.listen(PORT, () => console.log('API running on http://localhost:' + PORT)));

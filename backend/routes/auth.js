const router = require('express').Router();
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const User = require('../models/User');
const ah = require('../utils/asyncHandler');
const { requireAuth } = require('../middleware/auth');

const publicUser = u => ({ id: u._id, name: u.name, email: u.email, phone: u.phone || '', role: u.role });
const isStr = v => typeof v === 'string' && v.trim().length > 0;
const EMAIL_RX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

router.post('/register', ah(async (req, res) => {
  const { name, email, phone, password } = req.body || {}; // role is NEVER read from the body
  if (!isStr(name) || !isStr(email) || !isStr(phone) || typeof password !== 'string' || password.length < 6)
    return res.status(400).json({ message: 'All fields are required (password min 6 characters).' });
  const cleanEmail = email.trim().toLowerCase();
  if (!EMAIL_RX.test(cleanEmail))
    return res.status(400).json({ message: 'Please enter a valid email address.' });
  if (await User.findOne({ email: cleanEmail }))
    return res.status(409).json({ message: 'Email already registered.' });
  const user = await User.create({
    name: name.trim(), email: cleanEmail, phone: phone.trim(), role: 'customer',
    password: await bcrypt.hash(password, 10)
  });
  res.status(201).json({ user: publicUser(user) });
}));

router.post('/login', ah(async (req, res) => {
  const { email, password } = req.body || {};
  if (!isStr(email) || typeof password !== 'string' || !password)
    return res.status(400).json({ message: 'Email and password are required.' });
  const user = await User.findOne({ email: email.trim().toLowerCase() });
  if (!user || !(await bcrypt.compare(password, user.password)))
    return res.status(401).json({ message: 'Invalid email or password.' });
  const token = jwt.sign({ id: user._id }, process.env.JWT_SECRET, { expiresIn: '7d' });
  res.cookie('token', token, { httpOnly: true, sameSite: 'lax', path: '/', maxAge: 7 * 24 * 3600 * 1000 });
  res.json({ user: publicUser(user) });
}));

router.post('/logout', (req, res) => {
  res.clearCookie('token', { httpOnly: true, sameSite: 'lax', path: '/' });
  res.json({ message: 'Logged out.' });
});

router.get('/me', requireAuth, (req, res) => res.json({ user: publicUser(req.user) }));

module.exports = router;

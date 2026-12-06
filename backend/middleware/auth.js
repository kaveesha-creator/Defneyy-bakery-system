const jwt = require('jsonwebtoken');
const User = require('../models/User');

// Token comes from the httpOnly cookie (frontend uses credentials:'include')
async function loadUser(req) {
  const token = req.cookies && req.cookies.token;
  if (!token) return null;
  try {
    const { id } = jwt.verify(token, process.env.JWT_SECRET);
    return await User.findById(id).select('-password');
  } catch { return null; }
}

exports.optionalAuth = async (req, res, next) => { req.user = await loadUser(req); next(); };

exports.requireAuth = async (req, res, next) => {
  req.user = await loadUser(req);
  if (!req.user) return res.status(401).json({ message: 'Please log in.' });
  next();
};

exports.requireAdmin = [
  exports.requireAuth,
  (req, res, next) =>
    req.user.role === 'admin' ? next() : res.status(403).json({ message: 'Admin access only.' })
];

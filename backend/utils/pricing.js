// Pricing rules (same as the frontend). The SERVER decides the price, never the browser.
const SIZE_PRICE = { '1 kg': 2800, '2 kg': 5000, '3 kg': 7200 };
const DELIVERY_FEE = 300;
const flavourExtra = f => /Mocha/i.test(f || '') ? 300 : /Fudge/i.test(f || '') ? 500 : 0;
const themeExtra = t => /Birthday/i.test(t || '') ? 500
  : /Wedding/i.test(t || '') ? 1000
  : /Photo/i.test(t || '') ? 1200 : 0;
module.exports = { SIZE_PRICE, DELIVERY_FEE, flavourExtra, themeExtra };


const express = require("express");
const router = express.Router();

const {
    getAllProducts,
    getProductById,
    createProduct,
    updateProduct,
    deleteProduct,
    getLowStockProducts,
    updateProductStock
} = require("../controllers/productController");

const {
    protect,
    adminOnly
} = require("../middleware/authMiddleware");

// View low stock products
router.get("/low-stock", getLowStockProducts);

// View all products
router.get("/", getAllProducts);

// View single product
router.get("/:id", getProductById);

// Add product - Admin only
router.post("/", protect, adminOnly, createProduct);

// Update product - Admin only
router.put("/:id", protect, adminOnly, updateProduct);

// Update product stock - Admin only
router.put("/:id/stock", protect, adminOnly, updateProductStock);

// Delete product - Admin only
router.delete("/:id", protect, adminOnly, deleteProduct);

module.exports = router;

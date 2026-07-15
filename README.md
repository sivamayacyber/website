# AutoPartsHub — Backend Complete (Modules 1-6) + Frontend (Home, Shop, Auth, Cart, Checkout & Admin Dashboard)

## What's included

### Module 1 — Project Setup + Accounts
- Django 5 project skeleton (`config/`)
- Custom User model with roles (ADMIN, STAFF, CUSTOMER)
- JWT authentication (SimpleJWT) with token blacklist for logout
- Register, Login, Logout, Refresh Token, Profile, Change Password, Forgot/Reset Password

### Module 2 — Categories + Products
- `categories` app: parent/subcategory support, category images, admin CRUD
- `products` app:
  - Product model with auto-generated SKU, discount pricing, weight/dimensions, featured/best-seller flags
  - Multiple product images (`ProductImage`)
  - Vehicle compatibility (`VehicleCompatibility`, many-to-many with Product)
  - Reviews & ratings (`ProductReview`) with average rating calculation
  - Advanced search/filtering: name, brand, category, price range, vehicle company/model, in-stock, min rating, featured, best-seller
  - Sorting: price, newest, popularity (by review count), rating
  - Related products endpoint
  - Role-based write permissions (only Admin can create/edit/delete)

### Module 3 — Cart
- `cart` app: Cart (one per user), CartItem, Coupon
- Add to cart, update quantity, remove item, clear cart
- Save for later / move back to cart
- Stock validation on add and quantity update
- Coupon codes: percent or flat discount, min order value, validity window, usage limits
- Automatic totals: subtotal, 18% tax, flat ₹99 shipping (free above ₹999), coupon discount, grand total

### Module 4 — Orders + Email Notifications
- `orders` app: Order, OrderItem (price/name snapshot at purchase time), OrderStatusHistory
- Place order directly from cart — validates stock, decrements product quantity, clears cart, increments coupon usage
- Auto-generated order number (`ORD` + date + random hex)
- PDF invoice generation (via ReportLab) — attached to confirmation email and downloadable anytime
- Order confirmation email to customer (with invoice PDF) + notification email to admin
- Status-change emails to customer (Confirmed, Packed, Shipped, Out for Delivery, Delivered, Cancelled, etc.)
- Order tracking with full status history
- Customer self-service cancellation (only while Pending/Confirmed) — restocks inventory automatically
- Admin: view all orders (filterable by status), update order status + tracking number

### Module 5 — Inventory
- `inventory` app: `InventoryItem` (1-1 with Product), `StockMovement` (full audit log), `PurchaseEntry`
- `InventoryItem` extends Product's stock with reserved stock, min/max stock levels, computed available stock and status (`IN_STOCK` / `LOW_STOCK` / `OUT_OF_STOCK`)
- Every stock change (sale, cancellation/return, purchase, manual adjustment) is centralized through `inventory.services.record_movement()` and logged as a `StockMovement` — Orders module now routes through this for full traceability
- Signal auto-creates an `InventoryItem` whenever a new `Product` is created
- Purchase entries: log supplier restocks, auto-updates stock + movement history
- Manual stock adjustment (e.g. after a physical stock count) with reason logging
- Reserve / release stock (e.g. for pending payment orders) without changing actual quantity
- Low-stock / out-of-stock alert feed for admin dashboard

### Module 6 — Payments + Admin Dashboard
- `payments` app: `Payment` model tracking every transaction attempt against an order
  - COD: creates a pending payment record, settled on delivery
  - Razorpay / Stripe / UPI: creates a pending payment + mock gateway order id (swap in the real SDK call — the exact spot is commented in `payments/views.py`)
  - Verify endpoint simulates the gateway webhook/callback — updates payment + order status (Success → order `CONFIRMED` + `PAID`; Failure → order `payment_status = FAILED`)
  - Full payment history (customer) and filterable payment list (admin)
- `dashboard` app: pure aggregation endpoints (no new models) for the admin dashboard
  - Summary: total sales, monthly revenue, today's orders, pending/cancelled orders, total customers, low-stock count, top 5 products, recent orders, recent customers
  - Sales chart (daily last 30 days, or monthly) with order count + revenue
  - Orders-by-status breakdown (for a pie/bar chart)
  - Top-selling products by quantity and revenue

## Setup

1. Create a virtual environment and install dependencies:
   ```
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Create your `.env` file (copy `.env.example`) and fill in real values:
   ```
   cp .env.example .env
   ```

3. Create a PostgreSQL database matching your `.env` DB_NAME.

4. Run migrations:
   ```
   python manage.py makemigrations
   python manage.py migrate
   ```

5. Create a superuser:
   ```
   python manage.py createsuperuser
   ```

6. (Optional) Seed sample categories/products for testing:
   ```
   python manage.py seed_products
   ```

7. Run the server:
   ```
   python manage.py runserver
   ```

## API Endpoints

### Accounts (base: `/api/accounts/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `register/` | Create a new customer account |
| POST | `login/` | Get access + refresh JWT tokens |
| POST | `login/refresh/` | Refresh access token |
| POST | `logout/` | Blacklist refresh token |
| GET/PUT/PATCH | `profile/` | View or update logged-in user's profile |
| POST | `change-password/` | Change password (requires old password) |
| POST | `forgot-password/` | Sends reset link email |
| POST | `reset-password/` | Reset password using uid + token from email |

### Categories (base: `/api/categories/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | List categories (add `?top_level=true` for parents only) |
| GET | `/{slug}/` | Category detail with subcategories |
| POST | `/` | Create category (Admin only) |
| PUT/PATCH | `/{slug}/` | Update category (Admin only) |
| DELETE | `/{slug}/` | Delete category (Admin only) |

### Products (base: `/api/products/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | List products (paginated, filterable) |
| GET | `/{slug}/` | Product detail |
| POST | `/` | Create product (Admin only) |
| PUT/PATCH | `/{slug}/` | Update product (Admin only) |
| DELETE | `/{slug}/` | Delete product (Admin only) |
| GET | `/{slug}/related/` | Related products (same category) |
| GET/POST | `/{slug}/reviews/` | List or submit a review |
| GET | `/featured/` | Featured products |
| GET | `/best_sellers/` | Best-selling products |

**Filter query params:** `name`, `brand`, `category` (slug), `min_price`, `max_price`, `vehicle_company`, `vehicle_model`, `in_stock` (true/false), `min_rating`, `is_featured`, `is_best_seller`

**Search:** `?search=keyword` (matches name, brand, SKU, description, category name)

**Ordering:** `?ordering=price` / `-price` / `created_at` / `name` / `popularity` / `-popularity` / `rating`

Example:
```
GET /api/products/?category=brakes&min_price=1000&max_price=2000&vehicle_company=Maruti&ordering=-price
```

### Cart (base: `/api/cart/`, all require authentication)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | View current user's cart with totals |
| POST | `add/` | Add product to cart — `{product_id, quantity}` |
| POST | `update-quantity/` | Update item quantity — `{item_id, quantity}` |
| POST | `remove/` | Remove item — `{item_id}` |
| POST | `save-for-later/` | Move item to saved-for-later — `{item_id}` |
| POST | `move-to-cart/` | Move saved item back to cart — `{item_id}` |
| POST | `apply-coupon/` | Apply a coupon code — `{code}` |
| POST | `remove-coupon/` | Remove applied coupon |
| POST | `clear/` | Empty the cart |

Cart totals returned on every call: `subtotal`, `tax` (18%), `shipping` (₹99, free above ₹999 subtotal), `discount` (from coupon), `grand_total`, `item_count`.

### Orders (base: `/api/orders/`, all require authentication)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `place/` | Place order from current cart (shipping details + payment method) |
| GET | `/` | List logged-in user's order history |
| GET | `{order_number}/` | Order detail |
| POST | `{order_number}/cancel/` | Cancel order (only if Pending/Confirmed) — restocks items |
| GET | `{order_number}/track/` | Track order status + full status history |
| GET | `{order_number}/invoice/` | Download invoice PDF |
| GET | `admin/all/` | List all orders (Admin/Staff only, `?status=` filter) |
| PATCH | `{order_number}/status/` | Update order status + tracking number (Admin/Staff only) — triggers customer email |

`place/` body example:
```json
{
  "shipping_name": "Siva Kumar",
  "shipping_phone": "9876543210",
  "shipping_address_line": "12 Anna Nagar",
  "shipping_city": "Madurai",
  "shipping_state": "Tamil Nadu",
  "shipping_pincode": "625020",
  "payment_method": "COD"
}
```

### Inventory (base: `/api/inventory/`, Admin/Staff only)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | List all inventory items (`?status=low_stock` or `?status=out_of_stock`) |
| GET | `{product_id}/` | Inventory detail for a product |
| GET | `low-stock/` | Dedicated low-stock + out-of-stock alert feed |
| POST | `{product_id}/adjust/` | Set exact stock count — `{new_quantity, note}` (Admin only) |
| POST | `{product_id}/reserve/` | Reserve stock without changing quantity — `{quantity}` |
| POST | `{product_id}/release/` | Release previously reserved stock — `{quantity}` |
| GET/POST | `purchases/` | List / log a supplier purchase entry (Admin only) — auto-restocks |
| GET | `movements/` | Full stock movement audit log (`?product=<id>` to filter) |

### Payments (base: `/api/payments/`, all require authentication)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `initiate/` | Start a payment — `{order_number, gateway}` (`COD`/`RAZORPAY`/`STRIPE`/`UPI`) |
| POST | `verify/` | Simulate gateway callback — `{order_number, transaction_id, status, failure_reason?}` |
| GET | `/` | Logged-in user's payment history |
| GET | `admin/all/` | All payments (Admin/Staff only, `?status=` filter) |

### Dashboard (base: `/api/dashboard/`, Admin/Staff only)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `summary/` | Sales, revenue, order counts, customers, low-stock, top products, recent activity |
| GET | `sales-chart/` | `?period=daily` (last 30 days) or `?period=monthly` |
| GET | `orders-chart/` | Order counts grouped by status |
| GET | `top-products/` | Top-selling products (`?limit=`) |

## Testing (verified working)

Tested end-to-end using Django's APIClient:
- **Module 1:** Register → Login → Profile → Change password → Logout, all pass
- **Module 2:**
  - Category list/detail with subcategories ✓
  - Product list, brand filter, vehicle filter, price range filter, search ✓
  - Featured products endpoint ✓
  - Product detail with related products ✓
  - Customer blocked from creating products (403) ✓
  - Review submission updates average rating correctly ✓
  - Admin successfully creates a product (201) ✓
- **Module 3:**
  - Add to cart with correct subtotal/tax/shipping calculation ✓
  - Quantity update recalculates totals ✓
  - Save for later removes item from active subtotal; move-to-cart restores it ✓
  - Coupon (10% off, min order ₹1000) applies discount correctly ✓
  - Adding quantity beyond available stock correctly rejected (400) ✓
- **Module 4:**
  - Place order from cart: stock decremented correctly (50→47), order total matches cart total ✓
  - Confirmation email sent to customer (with PDF invoice attached) + admin notification email ✓
  - Invoice PDF downloads correctly (valid `application/pdf` response) ✓
  - Admin status update (Shipped + tracking number) triggers customer status email ✓
  - Admin order list and status update correctly restricted from customers (403) ✓
  - Cancelling a Shipped order correctly rejected (400); cancelling a Pending order restocks inventory (20→18→20) ✓
- **Module 5:**
  - InventoryItem auto-created via signal for every new product ✓
  - Manual stock adjustment (50→3) correctly flips status to `LOW_STOCK`; low-stock alert feed picks it up ✓
  - Reserve stock blocks over-reservation beyond available stock (400) ✓; release correctly reduces reserved amount ✓
  - Purchase entry restocks product and logs a `PURCHASE` movement (3→53) ✓
  - Placing and cancelling an order produces matching `SALE` (-2) and `RETURN` (+2) movements, fully reversible (20→18→20) ✓
- **Module 6:**
  - COD payment initiates as `PENDING` ✓
  - Razorpay payment initiate → verify SUCCESS correctly marks order `payment_status=PAID` and `status=CONFIRMED` ✓
  - Stripe payment initiate → verify FAILED correctly marks order `payment_status=FAILED` with reason recorded ✓
  - Payment history returns all of a customer's transactions ✓
  - Dashboard summary aggregates matched actual order/payment data exactly (sales total, today's orders, top product by quantity) ✓
  - Sales chart, orders-by-status chart, and top-products endpoints all return correct grouped data ✓
  - Customer correctly blocked from dashboard (403); admin payment list filter by status works ✓

## Roles
New registrations default to `CUSTOMER`. Promote a user to `STAFF` or `ADMIN` via Django Admin (`/admin/`) after creating a superuser.

## Notes
- SKU is auto-generated from category name + random hex on save — no manual input needed.
- `popularity` sort currently uses review count as a proxy; this will be refined against actual order/sales data once the Orders module is built.
- Stock is tracked on `Product.quantity` as the live sellable count, with `InventoryItem` layered on top for reserved stock, min/max levels, and status. Every change is logged as a `StockMovement` for a full audit trail.
- Emails use Django's SMTP backend by default (configure `EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD` in `.env` — for Gmail, use an App Password, not your regular password). For local testing without real SMTP, temporarily set `EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'` in settings to print emails to the console instead.
- Payment gateway integration is stubbed (mock gateway order IDs, simulated verify callback) — swap in real Razorpay/Stripe SDK calls where marked in `payments/views.py` once you have API keys.

## Full API Map

| App | Base path |
|-----|-----------|
| Accounts | `/api/accounts/` |
| Categories | `/api/categories/` |
| Products | `/api/products/` |
| Cart | `/api/cart/` |
| Orders | `/api/orders/` |
| Inventory | `/api/inventory/` |
| Payments | `/api/payments/` |
| Dashboard | `/api/dashboard/` |
| Django Admin | `/admin/` |

## Backend status: complete
All 6 backend modules are built and tested end-to-end.

## Frontend — in progress

Built so far: **Home** and **Shop (listing + detail)** pages. Design direction: a workshop/parts-catalog aesthetic — steel + safety-orange palette, condensed industrial headings (Oswald), stamped "part-plate" tags (IBM Plex Mono) used for SKUs and status badges, with a single hazard-stripe divider as the one deliberate visual flourish. Light/dark mode toggle included. Built with Django templates + Bootstrap 5 + vanilla JS (AJAX against the DRF API — no build step, no framework).

**How it's wired:**
- `storefront` app serves the HTML shell via plain `TemplateView`s (`/`, `/products/`, `/products/<slug>/`)
- All real data — products, categories, cart count, reviews — is fetched client-side from the DRF API you already have (`/api/...`), so the templates stay thin and the API is the single source of truth
- `static/js/api.js` — shared fetch wrapper: attaches the JWT bearer token from `localStorage`, auto-refreshes on 401, and exposes `Auth` helpers
- `static/js/product-card.js` — shared product card renderer + `addToCart()` used by both the home and listing pages
- `static/js/main.js` — navbar: theme toggle, login/logout state, live cart-count badge
- `static/js/home.js`, `products.js`, `product-detail.js` — page-specific logic (categories, filters/sort/pagination, gallery/tabs/reviews)

**Pages built:**
- **Home** (`/`) — hero with a vehicle/keyword finder that deep-links into the shop with filters pre-filled, live stats (part count, category count), category tiles, featured products, best sellers
- **Shop** (`/products/`) — sidebar filters (search, brand, vehicle company/model, price range, min rating, in-stock), sort dropdown (newest/price/rating/popularity/name), paginated grid, filters sync to the URL so results are shareable/bookmarkable
- **Product detail** (`/products/<slug>/`) — image gallery with thumbnails, price/discount/stock display, quantity stepper, add to cart, vehicle compatibility chips, description/specs/reviews tabs, review submission form, related products
- **Log In** (`/login/`) — auth form + inline "forgot password" panel (emails a reset link), respects `?next=` for post-login redirect
- **Sign Up** (`/register/`) — registration form with field-level error display (matches DRF's per-field error shape exactly), auto-logs in on success
- **Profile** (`/profile/`) — tabbed page: profile details (name, contact, address) and change password, with a sidebar showing username + role badge
- **Cart** (`/cart/`) — item list with quantity steppers, save-for-later / move-to-cart, remove, coupon code apply/remove, live order summary (subtotal/tax/shipping/discount/total), empty-cart state
- **Checkout** (`/checkout/`) — shipping form (pre-filled from profile), payment method selection (COD/Razorpay/Stripe/UPI), order summary, places the order then walks through payment: COD confirms immediately, other gateways show a clearly-labeled **sandbox simulation panel** (Simulate Success / Simulate Failure) since no real gateway keys are configured — wired to the same `/api/payments/verify/` endpoint a real webhook would hit
- **Admin Dashboard** (`/dashboard/`) — Admin/Staff only (client-side role check + backend 403 as the real gate). Stat cards (total sales, monthly revenue, today's orders, customers, pending/cancelled orders, low-stock alerts), a dual-axis revenue+orders line chart (daily/monthly toggle) and an orders-by-status doughnut chart via Chart.js, plus tables for top-selling products, low-stock products, recent orders, and recent customers. A "Admin Dashboard" link appears in the navbar only for Admin/Staff accounts.

**Verified:** all pages render without server errors, static files collect cleanly (`collectstatic`), and the full add-to-cart → apply-coupon → checkout → place-order → payment-verify sequence was tested against the live API with the exact request/response shapes the JS uses — including a full Razorpay-success and a Stripe-failure run, both producing the correct order/payment status. The dashboard was tested with real order/stock data seeded first — every field the charts and tables read (`product__name`, `user__username`, `stock_status`, etc.) was confirmed to match the actual API response shape, and customer accounts are correctly blocked (403) from all dashboard endpoints.

**Note on auth:** the JWT access/refresh tokens are stored in `localStorage` for simplicity (matches the header-based auth SimpleJWT already uses). This is fine for development and matches the spec's AJAX-based frontend, but is vulnerable to XSS in production — consider moving to httpOnly cookies with a thin Django view wrapping token refresh before going live.

### Frontend status: feature-complete for the core shopping + admin flow
Order history/tracking (a dedicated `/orders/` page with per-order detail and invoice download) was intentionally deferred — everything else a customer or admin needs is in place. Add it whenever you're ready; the backend endpoints (`/api/orders/`, `/api/orders/<order_number>/track/`, `/api/orders/<order_number>/invoice/`) are already built and tested.


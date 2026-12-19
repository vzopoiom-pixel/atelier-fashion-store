# ATELIER — Django Fashion Store

A Django e-commerce store for clothing and footwear featuring a searchable and filterable catalog, sorting, capsule category pages, product pages with size and color variants, JSON-cookie cart and wishlist, promo codes, sale pricing, user accounts with order history, and Telegram order notifications.

## Features

- **Storefront & Catalog:** Home page with a seasonal hero banner and quick filter bar, plus a catalog page (`/catalog/`) supporting search by name, description, and fabric composition, filters by category, brand, in-stock size, and price range, and sorting (`newest`, `price_asc`, `price_desc`).
- **Category Pages:** Dedicated collection pages (`/category/<slug>/`) with a product photo collage, price range stats, quick size chips, and sorting.
- **Product Detail Page:** Multi-image gallery with full-view and detail-zoom toggle, size and color variant selector (`ProductVariant`), sale price display (`discount_price`), and wishlist toggle (`♡` / `♥`).
- **JSON-Cookie Cart & Wishlist:** Client-side cookie persistence for cart items (`cart`), applied promo codes (`promo_code`), and favorites (`favorites`) with quantity capped at available `variant.stock`.
- **Promo Codes & Orders:** `PromoCode` model with percentage discounts and usage limits, atomic order placement (`/checkout/`) that deducts `variant.stock`, and automatic stock restoration when deleting orders from the profile page.
- **Users & Profiles:** Custom `User` model with email login, registration, authentication, profile editing, saved shipping addresses (`ShippingAddress`), and order history.
- **Django Admin:** List filters, search, inline editing for prices, sale prices, promo codes, and order statuses, plus `TabularInline` panels for variants, images, addresses, and order items.
- **Telegram Order Alerts:** Sends new order details and customer contact info via the Telegram Bot API using credentials loaded from `.env`.

## Main Routes

- `/` — Home page
- `/catalog/` — Catalog with search, filters, and sorting
- `/category/<slug>/` — Category collection page
- `/product/<slug>/` — Product detail page
- `/favorites/` — Saved favorite products
- `/cart/` — Shopping cart and promo code form
- `/checkout/` — Order checkout
- `/register/`, `/login/`, `/logout/` — Registration, login, and logout
- `/profile/` — User profile, saved addresses, and order history
- `/admin/` — Django administration panel

## Local Setup

1. Clone the repository and move into the project directory:

```bash
git clone https://github.com
cd atelier-fashion-store
```

2. Create and activate a virtual environment, then install dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

3. Optional: create a `.env` file next to `manage.py` to enable Telegram order notifications:

```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=
```

4. Apply database migrations, create a superuser, and start the development server:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0` in your browser.

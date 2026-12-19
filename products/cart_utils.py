import json
from decimal import Decimal
from .models import ProductVariant, PromoCode

CART_COOKIE_NAME = 'cart'
PROMO_COOKIE_NAME = 'promo_code'
FAV_COOKIE_NAME = 'favorites'
COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 дней


def get_raw_cart(request):
    raw = request.COOKIES.get(CART_COOKIE_NAME, '{}')
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            return {}
        return {str(k): int(v) for k, v in data.items() if int(v) > 0}
    except (ValueError, TypeError):
        return {}


def save_raw_cart(response, cart_dict):
    response.set_cookie(
        CART_COOKIE_NAME,
        json.dumps(cart_dict),
        max_age=COOKIE_MAX_AGE,
        samesite='Lax',
    )
    return response


def get_favorite_ids(request):
    raw = request.COOKIES.get(FAV_COOKIE_NAME, '[]')
    try:
        data = json.loads(raw)
        if not isinstance(data, list):
            return []
        return [int(x) for x in data if str(x).isdigit()]
    except (ValueError, TypeError):
        return []


def save_favorite_ids(response, fav_ids):
    unique_ids = list(dict.fromkeys(int(x) for x in fav_ids))
    response.set_cookie(
        FAV_COOKIE_NAME,
        json.dumps(unique_ids),
        max_age=COOKIE_MAX_AGE,
        samesite='Lax',
    )
    return response


def build_cart_context(request):
    raw_cart = get_raw_cart(request)
    if not raw_cart:
        return {
            'items': [],
            'subtotal': Decimal('0.00'),
            'discount_amount': Decimal('0.00'),
            'promo': None,
            'total_price': Decimal('0.00'),
            'total_count': 0,
        }

    variant_ids = [int(vid) for vid in raw_cart.keys() if vid.isdigit()]
    variants = (
        ProductVariant.objects
        .filter(id__in=variant_ids, product__is_active=True)
        .select_related('product', 'product__brand')
    )
    variant_map = {str(v.id): v for v in variants}

    items = []
    subtotal = Decimal('0.00')
    total_count = 0

    for vid, qty in raw_cart.items():
        variant = variant_map.get(vid)
        if not variant or variant.stock <= 0:
            continue
        safe_qty = min(qty, variant.stock)
        unit_price = variant.product.get_current_price()
        line_total = unit_price * safe_qty
        subtotal += line_total
        total_count += safe_qty
        items.append({
            'variant': variant,
            'product': variant.product,
            'unit_price': unit_price,
            'quantity': safe_qty,
            'line_total': line_total,
            'can_increase': safe_qty < variant.stock,
        })

    promo = None
    discount_amount = Decimal('0.00')
    code_str = request.COOKIES.get(PROMO_COOKIE_NAME, '').strip().upper()
    if code_str:
        candidate = PromoCode.objects.filter(code__iexact=code_str).first()
        if candidate and candidate.is_valid_code():
            promo = candidate
            discount_amount = (
                subtotal * Decimal(candidate.discount_percent) / Decimal('100')
            ).quantize(Decimal('0.01'))

    total_price = max(subtotal - discount_amount, Decimal('0.00'))

    return {
        'items': items,
        'subtotal': subtotal,
        'discount_amount': discount_amount,
        'promo': promo,
        'total_price': total_price,
        'total_count': total_count,
    }

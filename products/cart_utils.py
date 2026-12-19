import json
from decimal import Decimal
from .models import ProductVariant

CART_COOKIE_NAME = 'cart'
CART_COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 дней


def get_raw_cart(request):
    """Читает словарь {'variant_id': quantity} из JSON-cookie."""
    raw = request.COOKIES.get(CART_COOKIE_NAME, '{}')
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            return {}
        cleaned = {}
        for k, v in data.items():
            qty = int(v)
            if qty > 0:
                cleaned[str(k)] = qty
        return cleaned
    except (ValueError, TypeError):
        return {}


def save_raw_cart(response, cart_dict):
    """Сохраняет словарь корзины в cookie в формате JSON."""
    response.set_cookie(
        CART_COOKIE_NAME,
        json.dumps(cart_dict),
        max_age=CART_COOKIE_MAX_AGE,
        samesite='Lax',
    )
    return response


def build_cart_context(request):
    """Собирает товары из БД по данным cookie и считает итоговую сумму."""
    raw_cart = get_raw_cart(request)
    if not raw_cart:
        return {'items': [], 'total_price': Decimal('0.00'), 'total_count': 0}

    variant_ids = [int(vid) for vid in raw_cart.keys() if vid.isdigit()]
    variants = (
        ProductVariant.objects
        .filter(id__in=variant_ids, product__is_active=True)
        .select_related('product', 'product__brand')
    )
    variant_map = {str(v.id): v for v in variants}

    items = []
    total_price = Decimal('0.00')
    total_count = 0

    for vid, qty in raw_cart.items():
        variant = variant_map.get(vid)
        if not variant or variant.stock <= 0:
            continue
        safe_qty = min(qty, variant.stock)
        line_total = variant.product.price * safe_qty
        total_price += line_total
        total_count += safe_qty
        items.append({
            'variant': variant,
            'product': variant.product,
            'quantity': safe_qty,
            'line_total': line_total,
            'can_increase': safe_qty < variant.stock,
        })

    return {
        'items': items,
        'total_price': total_price,
        'total_count': total_count,
    }

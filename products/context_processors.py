from .cart_utils import get_raw_cart


def cart_counter(request):
    raw_cart = get_raw_cart(request)
    return {'cart_count': sum(raw_cart.values())}

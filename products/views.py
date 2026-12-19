from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.db.models import Q, Min, Max
from django.views.decorators.http import require_POST
from .telegram_utils import send_order_to_telegram
from .cart_utils import (
    CART_COOKIE_NAME,
    PROMO_COOKIE_NAME,
    COOKIE_MAX_AGE,
    build_cart_context,
    get_raw_cart,
    save_raw_cart,
    get_favorite_ids,
    save_favorite_ids,
)
from .forms import CustomUserCreationForm, UserProfileForm, ShippingAddressForm
from .models import (
    Category,
    Brand,
    Product,
    ProductVariant,
    PromoCode,
    ShippingAddress,
    Order,
    OrderItem,
)


def home_view(request):
    categories = Category.objects.filter(parent__isnull=True)
    products = Product.objects.filter(is_active=True).order_by('-created_at')[:8]

    context = {
        'categories': categories,
        'products': products,
        'filter_categories': Category.objects.all(),
        'brands': Brand.objects.all(),
        'available_sizes': ProductVariant.objects.values_list('size', flat=True).distinct(),
    }
    return render(request, 'products/home.html', context)


def catalog_view(request):
    products = Product.objects.filter(is_active=True)
    categories = Category.objects.all()
    brands = Brand.objects.all()

    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '')
    brand_slug = request.GET.get('brand', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    size = request.GET.get('size', '')
    sort = request.GET.get('sort', 'newest')

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(materials__icontains=query)
        )

    if category_slug:
        products = products.filter(category__slug=category_slug)

    if brand_slug:
        products = products.filter(brand__slug=brand_slug)

    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)

    if size:
        products = products.filter(variants__size__iexact=size, variants__stock__gt=0)

    sort_map = {
        'newest': '-created_at',
        'price_asc': 'price',
        'price_desc': '-price',
    }
    if sort not in sort_map:
        sort = 'newest'

    products = products.distinct().order_by(sort_map[sort], '-id')
    available_sizes = ProductVariant.objects.values_list('size', flat=True).distinct()

    context = {
        'products': products,
        'categories': categories,
        'brands': brands,
        'available_sizes': available_sizes,
        'selected_query': query,
        'selected_category': category_slug,
        'selected_brand': brand_slug,
        'min_price': min_price,
        'max_price': max_price,
        'selected_size': size,
        'selected_sort': sort,
    }
    return render(request, 'products/catalog.html', context)


def category_detail_view(request, slug):
    category = get_object_or_404(Category, slug=slug)
    subcategories = Category.objects.filter(parent=category)
    products = Product.objects.filter(
        Q(category=category) | Q(category__parent=category),
        is_active=True,
    )

    selected_size = request.GET.get('size', '')
    sort = request.GET.get('sort', 'newest')

    if selected_size:
        products = products.filter(
            variants__size__iexact=selected_size,
            variants__stock__gt=0,
        )

    sort_map = {
        'newest': '-created_at',
        'price_asc': 'price',
        'price_desc': '-price',
    }
    if sort not in sort_map:
        sort = 'newest'

    products = products.distinct().order_by(sort_map[sort], '-id')

    all_cat_products = Product.objects.filter(
        Q(category=category) | Q(category__parent=category),
        is_active=True,
    )
    stats = all_cat_products.aggregate(min_p=Min('price'), max_p=Max('price'))
    available_sizes = (
        ProductVariant.objects
        .filter(product__in=all_cat_products, stock__gt=0)
        .values_list('size', flat=True)
        .distinct()
    )
    cover_images = [p.get_main_image() for p in all_cat_products[:4] if p.get_main_image()]

    context = {
        'category': category,
        'subcategories': subcategories,
        'products': products,
        'available_sizes': available_sizes,
        'selected_size': selected_size,
        'selected_sort': sort,
        'total_items': all_cat_products.count(),
        'min_p': stats['min_p'],
        'max_p': stats['max_p'],
        'cover_images': cover_images,
    }
    return render(request, 'products/category_detail.html', context)


def product_detail_view(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    images = product.images.all().order_by('-is_main', 'order')
    variants = product.variants.all()
    is_favorite = product.id in get_favorite_ids(request)

    context = {
        'product': product,
        'images': images,
        'variants': variants,
        'is_favorite': is_favorite,
    }
    return render(request, 'products/product_detail.html', context)

def cart_view(request):
    cart_data = build_cart_context(request)
    return render(request, 'products/cart.html', cart_data)


@require_POST
def add_to_cart_view(request):
    variant_id = request.POST.get('variant_id', '')
    variant = get_object_or_404(ProductVariant, id=variant_id, product__is_active=True)

    raw_cart = get_raw_cart(request)
    key = str(variant.id)
    current_qty = raw_cart.get(key, 0)

    if variant.stock > 0:
        raw_cart[key] = min(current_qty + 1, variant.stock)

    response = redirect('cart')
    return save_raw_cart(response, raw_cart)


@require_POST
def update_cart_view(request, variant_id):
    variant = get_object_or_404(ProductVariant, id=variant_id, product__is_active=True)
    action = request.POST.get('action', '')
    raw_cart = get_raw_cart(request)
    key = str(variant.id)
    current_qty = raw_cart.get(key, 0)

    if action == 'increase':
        new_qty = min(current_qty + 1, variant.stock)
        if new_qty > 0:
            raw_cart[key] = new_qty
    elif action == 'decrease':
        new_qty = current_qty - 1
        if new_qty > 0:
            raw_cart[key] = new_qty
        else:
            raw_cart.pop(key, None)

    response = redirect('cart')
    return save_raw_cart(response, raw_cart)


@require_POST
def remove_from_cart_view(request, variant_id):
    raw_cart = get_raw_cart(request)
    raw_cart.pop(str(variant_id), None)
    response = redirect('cart')
    return save_raw_cart(response, raw_cart)


@require_POST
def apply_promo_view(request):
    code = request.POST.get('code', '').strip().upper()
    response = redirect('cart')
    promo = PromoCode.objects.filter(code__iexact=code).first()
    if promo and promo.is_valid_code():
        response.set_cookie(PROMO_COOKIE_NAME, promo.code.upper(), max_age=COOKIE_MAX_AGE, samesite='Lax')
    else:
        response.delete_cookie(PROMO_COOKIE_NAME)
    return response


@require_POST
def remove_promo_view(request):
    response = redirect('cart')
    response.delete_cookie(PROMO_COOKIE_NAME)
    return response


def favorites_view(request):
    fav_ids = get_favorite_ids(request)
    products = Product.objects.filter(id__in=fav_ids, is_active=True)
    return render(request, 'products/favorites.html', {'products': products, 'fav_ids': fav_ids})


@require_POST
def toggle_favorite_view(request, product_id):
    get_object_or_404(Product, id=product_id, is_active=True)
    fav_ids = get_favorite_ids(request)
    if product_id in fav_ids:
        fav_ids.remove(product_id)
    else:
        fav_ids.append(product_id)
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'catalog'
    response = redirect(next_url)
    return save_favorite_ids(response, fav_ids)


def checkout_view(request):
    cart_data = build_cart_context(request)
    if not cart_data['items']:
        return redirect('cart')

    error = None
    initial = {}
    if request.user.is_authenticated:
        full_name = f"{request.user.first_name} {request.user.last_name}".strip()
        initial['full_name'] = full_name
        initial['email'] = request.user.email
        initial['phone'] = request.user.phone
        default_addr = request.user.addresses.filter(is_default=True).first()
        if default_addr:
            initial['shipping_address'] = (
                f"{default_addr.city}, {default_addr.street}, {default_addr.postal_code}"
            )

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        shipping_address = request.POST.get('shipping_address', '').strip()
        comment = request.POST.get('comment', '').strip()

        if not all([full_name, email, phone, shipping_address]):
            error = "Будь ласка, заповніть усі обов'язкові поля."
        else:
            ordered_items = []
            with transaction.atomic():
                order = Order.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    status='new',
                    full_name=full_name,
                    email=email,
                    phone=phone,
                    shipping_address=shipping_address,
                    total_price=cart_data['total_price'],
                    comment=comment,
                )
                for item in cart_data['items']:
                    variant = ProductVariant.objects.select_for_update().get(
                        id=item['variant'].id
                    )
                    qty = min(item['quantity'], variant.stock)
                    if qty <= 0:
                        continue
                    OrderItem.objects.create(
                        order=order,
                        variant=variant,
                        price=item['unit_price'],
                        quantity=qty,
                    )
                    variant.stock -= qty
                    variant.save(update_fields=['stock'])
                    ordered_items.append({
                        'variant': variant,
                        'quantity': qty,
                        'line_total': item['unit_price'] * qty,
                    })

                if cart_data['promo']:
                    PromoCode.objects.filter(id=cart_data['promo'].id).update(
                        used_count=cart_data['promo'].used_count + 1
                    )

            send_order_to_telegram(order, ordered_items)
            response = render(request, 'products/checkout_success.html', {'order': order})
            response.delete_cookie(CART_COOKIE_NAME)
            response.delete_cookie(PROMO_COOKIE_NAME)
            return response

    context = {
        **cart_data,
        'error': error,
        'initial': initial,
    }
    return render(request, 'products/checkout.html', context)

def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('profile')
    else:
        form = CustomUserCreationForm()

    return render(request, 'users/register.html', {'form': form})


class CustomLoginView(LoginView):
    template_name = 'users/login.html'
    redirect_authenticated_user = True


@login_required
def profile_view(request):
    user = request.user
    addresses = user.addresses.all()
    orders = (
        Order.objects
        .filter(Q(user=user) | Q(email__iexact=user.email))
        .prefetch_related('items__variant__product')
        .order_by('-created_at')
    )

    profile_form = UserProfileForm(instance=user)
    address_form = ShippingAddressForm()

    if request.method == 'POST':
        if 'update_profile' in request.POST:
            profile_form = UserProfileForm(request.POST, instance=user)
            if profile_form.is_valid():
                profile_form.save()
                return redirect('profile')

        elif 'add_address' in request.POST:
            address_form = ShippingAddressForm(request.POST)
            if address_form.is_valid():
                new_address = address_form.save(commit=False)
                new_address.user = user
                if new_address.is_default:
                    user.addresses.update(is_default=False)
                new_address.save()
                return redirect('profile')

    context = {
        'profile_form': profile_form,
        'address_form': address_form,
        'addresses': addresses,
        'orders': orders,
    }
    return render(request, 'users/profile.html', context)


@login_required
def delete_address_view(request, address_id):
    address = get_object_or_404(ShippingAddress, id=address_id, user=request.user)
    if request.method == 'POST':
        address.delete()
    return redirect('profile')


def _restore_order_stock(orders_queryset):
    order_items = (
        OrderItem.objects
        .filter(order__in=orders_queryset)
        .select_related('variant')
    )
    for item in order_items:
        variant = ProductVariant.objects.select_for_update().get(id=item.variant_id)
        variant.stock += item.quantity
        variant.save(update_fields=['stock'])


@login_required
@require_POST
def delete_order_view(request, order_id):
    with transaction.atomic():
        orders_qs = Order.objects.filter(
            Q(user=request.user) | Q(email__iexact=request.user.email),
            id=order_id,
        )
        order = get_object_or_404(orders_qs)
        _restore_order_stock(Order.objects.filter(id=order.id))
        order.delete()
    return redirect('profile')


@login_required
@require_POST
def clear_orders_view(request):
    with transaction.atomic():
        orders_qs = Order.objects.filter(
            Q(user=request.user) | Q(email__iexact=request.user.email)
        )
        _restore_order_stock(orders_qs)
        orders_qs.delete()
    return redirect('profile')

from django.urls import path
from django.contrib.auth.views import LogoutView
from .views import (
    home_view,
    catalog_view,
    category_detail_view,
    product_detail_view,
    cart_view,
    add_to_cart_view,
    update_cart_view,
    remove_from_cart_view,
    checkout_view,
    register_view,
    CustomLoginView,
    profile_view,
    delete_address_view,
    delete_order_view,
    clear_orders_view,
)

urlpatterns = [
    path('', home_view, name='home'),
    path('catalog/', catalog_view, name='catalog'),
    path('category/<slug:slug>/', category_detail_view, name='category_detail'),
    path('product/<slug:slug>/', product_detail_view, name='product_detail'),
    path('cart/', cart_view, name='cart'),
    path('cart/add/', add_to_cart_view, name='add_to_cart'),
    path('cart/update/<int:variant_id>/', update_cart_view, name='update_cart'),
    path('cart/remove/<int:variant_id>/', remove_from_cart_view, name='remove_from_cart'),
    path('checkout/', checkout_view, name='checkout'),
    path('register/', register_view, name='register'),
    path('login/', CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', profile_view, name='profile'),
    path('profile/address/delete/<int:address_id>/', delete_address_view, name='delete_address'),
    path('profile/order/delete/<int:order_id>/', delete_order_view, name='delete_order'),
    path('profile/orders/clear/', clear_orders_view, name='clear_orders'),
]

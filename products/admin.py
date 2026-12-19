from django.contrib import admin

# Register your models here.
from .models import User,ShippingAddress, Category,Brand,  Product, ProductVariant, ProductImage, Cart ,CartItem, Order, OrderItem


admin.site.register(User)
admin.site.register(ShippingAddress)
admin.site.register(Category)
admin.site.register(Brand)
admin.site.register(Product)
admin.site.register(ProductVariant)
admin.site.register(ProductImage)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Order)
admin.site.register(OrderItem)
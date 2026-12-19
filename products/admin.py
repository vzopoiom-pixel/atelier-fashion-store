from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
    User,
    ShippingAddress,
    Category,
    Brand,
    Product,
    ProductVariant,
    ProductImage,
    PromoCode,
    Order,
    OrderItem,
)


class ShippingAddressInline(admin.TabularInline):
    model = ShippingAddress
    extra = 0


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'username', 'first_name', 'last_name', 'phone', 'is_staff')
    search_fields = ('email', 'username', 'phone')
    inlines = [ShippingAddressInline]
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Додатково', {'fields': ('phone',)}),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'parent')
    list_filter = ('parent',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'brand', 'price', 'discount_price', 'is_active', 'created_at')
    list_filter = ('is_active', 'category', 'brand', 'created_at')
    list_editable = ('price', 'discount_price', 'is_active')
    search_fields = ('name', 'description', 'materials')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductVariantInline, ProductImageInline]


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_percent', 'is_active', 'used_count', 'usage_limit')
    list_filter = ('is_active',)
    list_editable = ('discount_percent', 'is_active', 'usage_limit')
    search_fields = ('code',)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('variant', 'price', 'quantity')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'email', 'phone', 'status', 'total_price', 'is_paid', 'created_at')
    list_filter = ('status', 'is_paid', 'created_at')
    list_editable = ('status', 'is_paid')
    search_fields = ('id', 'full_name', 'email', 'phone')
    readonly_fields = ('created_at',)
    inlines = [OrderItemInline]

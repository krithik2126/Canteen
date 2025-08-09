from django.contrib import admin
from .models import FoodItem, Cart, CartItem, Order

admin.site.register(FoodItem)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Order)

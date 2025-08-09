from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login as auth_login, logout as auth_logout
from .models import FoodItem, Cart, CartItem, Order
from django.conf import settings
from django.urls import reverse
import paypalrestsdk
from django.http import HttpResponse

# PayPal configuration
paypalrestsdk.configure({
    "mode": "sandbox",  # or "live" in production
    "client_id": settings.PAYPAL_CLIENT_ID,
    "client_secret": settings.PAYPAL_CLIENT_SECRET,
})

def index(request):
    return render(request, 'canteen/index.html')

def contact(request):
    if request.method == 'POST':
        # Handle form submission here
        pass
    return render(request, 'canteen/contact.html')
def canteen(request):
    # Your logic here
    return render(request, 'canteen/canteen.html')

def blog(request):
    return render(request, 'canteen/blog.html')

def food_list(request):
    foods = FoodItem.objects.filter(available=True)
    cart_item_count = 0
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
        cart_item_count = sum(item.quantity for item in cart.items.all())
    return render(request, 'canteen/food_list.html', {'foods': foods, 'cart_item_count': cart_item_count})

@login_required
def add_to_cart(request, food_id):
    food = get_object_or_404(FoodItem, id=food_id)
    cart, created = Cart.objects.get_or_create(user=request.user)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, food_item=food)
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    else:
        cart.items.add(cart_item)
    return redirect('food_list')

@login_required
def view_cart(request):
    cart = Cart.objects.get(user=request.user)
    cart_items = cart.items.all()
    total = sum(item.food_item.price * item.quantity for item in cart_items)
    return render(request, 'canteen/cart.html', {'cart': cart, 'cart_items': cart_items, 'total': total})

@login_required
def update_cart(request, cart_item_id, action):
    cart_item = get_object_or_404(CartItem, id=cart_item_id)
    if action == 'increase':
        cart_item.quantity += 1
    elif action == 'decrease' and cart_item.quantity > 1:
        cart_item.quantity -= 1
    cart_item.save()
    return redirect('view_cart')

@login_required
def remove_from_cart(request, cart_item_id):
    cart_item = get_object_or_404(CartItem, id=cart_item_id)
    cart_item.delete()
    return redirect('view_cart')

@login_required
def place_order(request):
    cart = get_object_or_404(Cart, user=request.user)
    if request.method == 'POST':
        payment_mode = request.POST.get('payment_mode')
        if payment_mode == 'Online':
            try:
                payment = paypalrestsdk.Payment({
                    "intent": "sale",
                    "payer": {"payment_method": "paypal"},
                    "transactions": [{
                        "item_list": {
                            "items": [{
                                "name": item.food_item.name,
                                "sku": str(item.food_item.id),
                                "price": str(item.food_item.price),
                                "currency": "INR",
                                "quantity": item.quantity
                            } for item in cart.items.all()]
                        },
                        "amount": {
                            "total": str(sum(item.food_item.price * item.quantity for item in cart.items.all())),
                            "currency": "INR"
                        },
                        "description": "Canteen order payment."
                    }],
                    "redirect_urls": {
                        "return_url": request.build_absolute_uri(reverse('paypal_return')),
                        "cancel_url": request.build_absolute_uri(reverse('view_cart')),
                    }
                })

                if payment.create():
                    return redirect(payment.links[1].href)
                else:
                    print(payment.error)
                    return redirect('view_cart')
            except Exception as e:
                print(f"An error occurred: {e}")
                return HttpResponse("An error occurred while processing your payment. Please try again later.")
        else:
            order = Order.objects.create(user=request.user, payment_mode=payment_mode)
            order.items.set(cart.items.all())
            cart.items.clear()
            return redirect('order_list')
    return render(request, 'canteen/place_order.html')

@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, 'canteen/order_list.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'canteen/order_detail.html', {'order': order})

def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('food_list')
    else:
        form = UserCreationForm()
    return render(request, 'registration/signup.html', {'form': form})

@login_required
def paypal_return(request):
    payment_id = request.GET.get('paymentId')
    payer_id = request.GET.get('PayerID')
    payment = paypalrestsdk.Payment.find(payment_id)

    if payment.execute({"payer_id": payer_id}):
        order = Order.objects.create(user=request.user, payment_mode='Online')
        cart = get_object_or_404(Cart, user=request.user)
        order.items.set(cart.items.all())
        cart.items.clear()
        return redirect('order_list')
    else:
        print(payment.error)
        return redirect('view_cart')

def custom_logout(request):
    auth_logout(request)
    return redirect('login')

@login_required
def profile(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        request.user.email = email
        request.user.save()
        return redirect('profile')
    
    return render(request, 'canteen/profile.html')

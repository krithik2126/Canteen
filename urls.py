from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    # Admin interface
    path('admin/', admin.site.urls),

    # Include URLs from the canteen app
    path('', include('canteen.urls')),

    # Include Django's built-in authentication URLs
    path('accounts/', include('django.contrib.auth.urls')),
]

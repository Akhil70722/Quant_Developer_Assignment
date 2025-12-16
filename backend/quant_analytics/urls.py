"""
URL configuration for quant_analytics project.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # Single unified backend app (core is sibling to quant_analytics)
    path('api/', include('core.urls')),
]


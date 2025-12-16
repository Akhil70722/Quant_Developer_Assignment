"""
ASGI config for quant_analytics project.
"""
import os

from django.core.asgi import get_asgi_application

# Settings module (manage.py and asgi.py are in backend/, so quant_analytics is sibling)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'quant_analytics.settings')

application = get_asgi_application()


"""
WSGI config for quant_analytics project.
"""
import os

from django.core.wsgi import get_wsgi_application

# Settings module (manage.py and wsgi.py are in backend/, so quant_analytics is sibling)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'quant_analytics.settings')

application = get_wsgi_application()


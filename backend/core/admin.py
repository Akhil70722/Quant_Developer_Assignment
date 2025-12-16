from django.contrib import admin
from .models import Tick, Alert, AlertEvent


@admin.register(Tick)
class TickAdmin(admin.ModelAdmin):
    list_display = ('symbol', 'ts', 'price', 'qty')
    list_filter = ('symbol',)
    readonly_fields = ('symbol', 'ts', 'price', 'qty')
    ordering = ('-ts',)
    search_fields = ('symbol',)


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('id', 'symbol_x', 'symbol_y', 'threshold', 'direction', 'active', 'created_at')
    list_filter = ('active', 'direction')
    search_fields = ('symbol_x', 'symbol_y')
    readonly_fields = ('created_at', 'last_triggered_at')


@admin.register(AlertEvent)
class AlertEventAdmin(admin.ModelAdmin):
    list_display = ('alert', 'ts', 'zscore')
    list_filter = ('alert',)
    readonly_fields = ('alert', 'ts', 'zscore')
    ordering = ('-ts',)


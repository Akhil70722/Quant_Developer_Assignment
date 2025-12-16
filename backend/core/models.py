from django.db import models


class Tick(models.Model):
    """Raw tick data from Binance."""

    symbol = models.CharField(max_length=20, db_index=True)
    ts = models.IntegerField(db_index=True)  # epoch seconds
    price = models.FloatField()
    qty = models.FloatField()

    class Meta:
        db_table = "ticks"
        indexes = [
            models.Index(fields=["symbol", "ts"]),
        ]
        ordering = ["-ts"]

    def __str__(self) -> str:
        return f"{self.symbol} @ {self.ts}: {self.price} x {self.qty}"


class Alert(models.Model):
    """Alert definition for z-score thresholds."""

    symbol_x = models.CharField(max_length=20)
    symbol_y = models.CharField(max_length=20)
    threshold = models.FloatField()
    direction = models.CharField(max_length=10)  # 'above' or 'below'
    window = models.IntegerField()  # rolling window length
    timeframe = models.CharField(max_length=10)  # e.g. '1s', '1min', '5min'
    active = models.BooleanField(default=True)
    created_at = models.IntegerField()  # epoch seconds
    last_triggered_at = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Alert #{self.id}: {self.symbol_x}/{self.symbol_y} z-score {self.direction} {self.threshold}"


class AlertEvent(models.Model):
    """Record of when an alert was triggered."""

    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, related_name="events")
    ts = models.IntegerField(db_index=True)  # epoch seconds
    zscore = models.FloatField()

    class Meta:
        db_table = "alert_events"
        ordering = ["-ts"]

    def __str__(self) -> str:
        return f"Alert {self.alert_id} triggered at {self.ts}: z-score={self.zscore}"



from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        """
        Start background ingestion when Django starts (runserver/uwsgi/gunicorn).
        """
        from . import tasks

        try:
            tasks.start_ingestion_if_needed()
        except Exception:  # noqa: BLE001
            # Avoid crashing on migrations/management commands
            import logging

            logging.getLogger(__name__).warning("Ingestion not started (management command context).")



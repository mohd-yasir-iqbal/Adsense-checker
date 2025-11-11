# core/tasks.py
from celery import shared_task
from django.utils import timezone
from .views import perform_deep_check  # import function implemented next
from .models import DomainCheck

@shared_task(bind=True, acks_late=True)
def deep_check_task(self, domain):
    """
    Background deep check for a domain.
    Calls perform_deep_check (which performs heavier/extra checks),
    then updates or creates DomainCheck record.
    """
    try:
        result = perform_deep_check(domain)
        DomainCheck.objects.update_or_create(
            domain=domain,
            defaults={
                "status": result["status"],
                "confidence": result["confidence"],
                "notes": result["notes"],
                "whois_data": result.get("whois_data"),
                "ssl_expiry": result.get("ssl_expiry"),
                "method": "deep",
                "response_time": result.get("response_time"),
                "checked_at": timezone.now(),
            }
        )
        return {"domain": domain, "status": result["status"]}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30, max_retries=3)

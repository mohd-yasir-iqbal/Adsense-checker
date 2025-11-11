# core/models.py
from django.db import models
from django.utils import timezone

class DomainCheck(models.Model):
    """
    Stores AdSense check results.
    Unique by domain to allow cache/lookups.
    """
    STATUS_CHOICES = [
        ('Eligible', 'Eligible'),
        ('Banned', 'Banned'),
        ('Unknown', 'Unknown'),
    ]

    domain = models.CharField(max_length=255, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    confidence = models.IntegerField(default=0)
    notes = models.TextField(blank=True, null=True)
    checked_at = models.DateTimeField(default=timezone.now)
    method = models.CharField(max_length=10, default='quick')  # quick/deep
    whois_data = models.JSONField(blank=True, null=True)
    ssl_expiry = models.DateTimeField(blank=True, null=True)
    response_time = models.FloatField(blank=True, null=True)

    # analytics counters
    checks_count = models.IntegerField(default=0)  # how many times checked

    def is_fresh(self, ttl_hours=24):
        """Return True if record is newer than ttl_hours."""
        return (timezone.now() - self.checked_at).total_seconds() < ttl_hours * 3600

    def mark_checked(self):
        """Increment checks counter and update timestamp."""
        self.checks_count += 1
        self.checked_at = timezone.now()
        self.save(update_fields=['checks_count', 'checked_at'])

    def __str__(self):
        return f"{self.domain} - {self.status} ({self.confidence}%)"


class CheckRequestLog(models.Model):
    """
    Stores minimal logs for each incoming check request.
    Avoid storing sensitive PII.
    """
    domain = models.CharField(max_length=255)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.domain} @ {self.timestamp}"


#Contact us
class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.subject}"
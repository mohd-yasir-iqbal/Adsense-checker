from django.contrib import admin
from .models import DomainCheck, CheckRequestLog, ContactMessage
# Register your models here.

@admin.register(DomainCheck)
class DomainCheckAdmin(admin.ModelAdmin):
    list_display = ('domain', 'status', 'confidence', 'checked_at', 'checks_count')
    search_fields = ('domain', 'notes')
    readonly_fields = ('checked_at',)
    list_filter = ('status',)
    ordering = ('-checked_at',)


@admin.register(CheckRequestLog)
class CheckRequestLogAdmin(admin.ModelAdmin):
    list_display = ('domain', 'ip', 'timestamp')
    search_fields = ('domain', 'ip')
    readonly_fields = ('timestamp',)
    ordering = ('-timestamp',)

#Contact
admin.site.register(ContactMessage)
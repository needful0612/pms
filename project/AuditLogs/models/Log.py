from django.db import models
import uuid
from datetime import timedelta
from Authentication.models import CustomUser

class Log(models.Model):
    log_id = models.UUIDField(default=uuid.uuid4, unique=True, primary_key=True)
    user = models.ForeignKey(CustomUser, null=True, on_delete=models.SET_NULL)
    ip = models.GenericIPAddressField(null=True, blank=True)
    
    category = models.CharField(max_length=255)
    action = models.CharField(max_length=255, null=True, blank=True)
    status = models.CharField(max_length=255, null=True, blank=True)
    details = models.TextField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"[{self.category}] {self.action or 'Log'} at {self.created_at.strftime('%Y-%m-%d %H:%M')}"

    class Meta:
        db_table = "auditlogs_logs"
        indexes = [
            models.Index(fields=['user', 'category']),
            models.Index(fields=['created_at']),
        ]
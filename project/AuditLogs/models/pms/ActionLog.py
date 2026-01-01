from django.db import models
import uuid
from datetime import timedelta
from pms.models import ProjectMember

class ActionLog(models.Model):
    LOG_LEVEL_CHOICES = [
        ('INFO', 'Information'),
        ('WARNING', 'Warning'),
        ('ERROR', 'Error'),
    ]
    
    log_id = models.UUIDField(default=uuid.uuid4, unique=True, primary_key=True)
    project_member = models.ForeignKey(ProjectMember, null=True, on_delete=models.SET_NULL)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent  = models.CharField(max_length=255, null=True, blank=True)
    
    category = models.CharField(max_length=255)
    action = models.CharField(max_length=255, null=True, blank=True)
    status = models.CharField(max_length=255, null=True, blank=True)
    details = models.TextField()
    log_level = models.CharField(max_length=10, choices=LOG_LEVEL_CHOICES, default='INFO')
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"[{self.category}] {self.action or 'Log'} at {self.created_at.strftime('%Y-%m-%d %H:%M')}"

    class Meta:
        db_table = "auditlogs_pms_action_logs"
        indexes = [
            models.Index(fields=['project_member', 'category']),
            models.Index(fields=['created_at']),
            models.Index(fields=['category'])
        ]
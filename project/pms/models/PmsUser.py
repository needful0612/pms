import uuid
from django.db import models
from django.utils import timezone

class PmsUser(models.Model):
    """
    user inside this system
    """
    user_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    external_id = models.UUIDField(
        unique=True,
        help_text="Unique ID provided by the external SSO system/Auth token."
    )
    display_name = models.CharField(max_length=100, unique=True)
    
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    @property
    def is_deleted(self):
        return self.deleted_at is not None

    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save()

    def __str__(self):
        return f"{self.external_id}"
        
    class Meta:
        db_table = "pms_user"
        indexes = [
            models.Index(fields=['is_active', 'deleted_at']), 
            models.Index(fields=['deleted_at']),
            models.Index(fields=['is_active']),
        ]
import uuid
from django.db import models
from django.utils import timezone
from datetime import timedelta
from .CustomUser import CustomUser
#fix issued_at->iat, expiration ->exp(datetime to int)
class RefreshToken(models.Model):
    refresh_token_id = models.UUIDField(default=uuid.uuid4, unique=True, primary_key=True)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE) # select_related('user'), prefetch_related
    
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    is_revoked = models.BooleanField(default=False)
    reason = models.CharField(max_length=255, blank=True)
    
    remember_me = models.BooleanField(default=False)

    created_at = models.DateTimeField() # will be filled upon token creation
    last_used_at = models.DateTimeField()
    expired_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"Token for {self.user.name} (ID: {self.refresh_token_id})"
    
    @property
    def is_valid(self):
        
        if self.is_revoked:
            return False
            
        if timezone.now() >= self.expired_at:
            return False
            
        return True

    class Meta:
        db_table = "authentication_refresh_token"
        indexes = [
            models.Index(fields=['user', 'expired_at']),
            models.Index(fields=['user', 'ip', 'user_agent']),
            models.Index(fields=['user', 'revoked_at']),
            models.Index(fields=['user', 'last_used_at']),
            models.Index(fields=['expired_at', 'is_revoked']),
        ]
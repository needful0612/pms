import uuid
from django.db import models
from django.contrib.auth.hashers import make_password, check_password
# suggest not importing other models in case circular import
class CustomUser(models.Model):
    user_id = models.UUIDField(default=uuid.uuid4, unique=True, primary_key=True)
    name = models.CharField(max_length=255, blank=True)
    
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=255, unique=True)
    password = models.CharField(max_length=128, blank=True)
    
    # sso app level permission
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    last_active = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)
    
    @property
    def is_valid(self):
        
        if self.is_deleted:
            return False
            
        if not self.is_active:
            return False
            
        return True

    class Meta:
        db_table = "authentication_user"
        
    def __str__(self):
        return self.username
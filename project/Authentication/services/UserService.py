from Authentication.models import CustomUser
from django.utils import timezone
from django.db.models import Q

def create_user(email, username, raw_password, name="", is_staff=False):
    try:
        if CustomUser.objects.filter(username=username).exists():
            raise ValueError(f"The username '{username}' is already taken.")

        if CustomUser.objects.filter(email=email).exists():
            raise ValueError(f"The email '{email}' is already in use.")
        
        user = CustomUser(
            username=username,
            email=email,
            name=name,
            is_staff=is_staff
        )
        
        user.set_password(raw_password)
        user.save()
        
        return user
    
    except Exception as e:
        raise e

def authenticate_user(identifier, raw_password):
    try:
        user = CustomUser.objects.filter(username=identifier).first() or CustomUser.objects.filter(email=identifier).first()
        
        if user:
            if user.check_password(raw_password):
                user.last_active = timezone.now()
                user.save()
                return user
            else:
                return None
        else:
            return None

    except Exception as e:
        raise e
    
"""
如果user刪除或非啟用(inactive),回傳為None
"""
def get_user_by_condition(email=None, username=None, name=None):
    try:
        
        user = CustomUser.objects.filter(
            Q(email=email) | Q(username=username) | Q(name=name),
            is_active=True,
            is_deleted=False
        ).first()

        return user if user else None

    except Exception as e:
        raise e

def get_user_by_user_id(user_id):
    try:
        user = CustomUser.objects.filter(user_id=user_id).first()
        if user and user.is_active == True and user.is_deleted == False:
            return user
        else:
            return None

    except Exception as e:
        raise e
from pms.models import PmsUser

from pms.services.other.cool_name_generator import get_cool_name

from django.core.exceptions import ObjectDoesNotExist
from django.db import IntegrityError, transaction

class PmsUserService:
    def __init__(self):
        pass

    def read_or_create_user_by_external_id(self, external_id) -> PmsUser:
        user = PmsUser.objects.filter(external_id=external_id).first()
        
        if user:
            if user.deleted_at:
                # deleted user will still be returned
                # log or inform user account has been suspeneded, 
                pass
            return user

        display_name = get_cool_name()
        
        while PmsUser.objects.filter(display_name=display_name).exists():
            display_name = get_cool_name()

        try:
            with transaction.atomic():
                return PmsUser.objects.create(
                    external_id=external_id,
                    display_name=display_name
                )
        except IntegrityError:
            return PmsUser.objects.get(external_id=external_id)

        
    def read_PmsUser_by_user_id(self, user_id):
        user = self._get_PmsUser_by_user_id(user_id)
        return user
        
    def read_PmsUser_by_display_name(self, display_name):
        return self._get_PmsUser_by_display_name(display_name)
    
    def update_user_display_name(self, external_id, new_display_name):
        user = self._get_PmsUser_by_external_id(external_id=external_id)
        user.display_name=new_display_name
        user.save()

        return user
        
    def deactivate_user(self, user_id):
        user = self._get_PmsUser_by_user_id(user_id)

        if not user.is_active:
            raise Exception("User is already deactivated.")
            
        user.is_active = False
        user.save()
            
        return user
            
    def activate_user(self, user_id):
        user = self._get_PmsUser_by_user_id(user_id)

        if user.is_active:
            raise Exception("User is already active.")
            
        user.is_active = True
        user.save()
            
        return user

    def delete_user(self, user_id):
        user = self._get_PmsUser_by_user_id(user_id)

        user.soft_delete()
        return user

    def _get_PmsUser_by_external_id(self, external_id):
        try:
            user = PmsUser.objects.get(external_id=external_id, deleted_at__isnull=True)
            return user
        except PmsUser.DoesNotExist:
            raise ObjectDoesNotExist(f"User with external_id {external_id} does not exist.")
    
    def _get_PmsUser_by_user_id(self, user_id):
        try:
            user = PmsUser.objects.get(user_id=user_id, deleted_at__isnull=True)
            return user
        except PmsUser.DoesNotExist:
            raise ObjectDoesNotExist(f"User with user_id {user_id} does not exist.")
        
    def _get_PmsUser_by_display_name(self, display_name):
        try:
            user = PmsUser.objects.get(display_name=display_name, deleted_at__isnull=True)
            return user
        except PmsUser.DoesNotExist:
            raise ObjectDoesNotExist(f"User with user_id {display_name} does not exist.")
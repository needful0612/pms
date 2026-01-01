from pms.models import PmsUser

import uuid
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

class PmsUserService:
    def __init__(self, external_id: uuid.UUID):
        self.external_id = external_id

    def get_or_create_user(self):
        try:
            user = PmsUser.objects.get(external_id=self.external_id)
            return user

        except PmsUser.DoesNotExist:
            user = PmsUser.objects.create(
                external_id=self.external_id
            )
            return user
        except Exception as e:
            raise Exception(f"Error: {str(e)}")
        
    def deactivate_user(self):
        try:
            user = PmsUser.objects.get(external_id=self.external_id)

            if not user.is_active:
                raise Exception("User is already deactivated.")
            
            user.is_active = False
            user.save()
            
            return user

        except PmsUser.DoesNotExist:
            raise ObjectDoesNotExist(f"User with external_id {self.external_id} does not exist.")
        except Exception as e:
            raise Exception(f"Error: {str(e)}")
            
    def activate_user(self):
        try:
            user = PmsUser.objects.get(external_id=self.external_id)

            if user.is_active:
                raise Exception("User is already active.")
            
            if user.is_deleted:
                raise Exception("Cannot activate an archived user. Restore them first by clearing `deleted_at`.")

            user.is_active = True
            user.save()
            
            return user

        except PmsUser.DoesNotExist:
            raise ObjectDoesNotExist(f"User with external_id {self.external_id} does not exist.")
        except Exception as e:
            raise Exception(f"Error: {str(e)}")

    def delete_user(self):
        try:
            user = PmsUser.objects.get(external_id=self.external_id)

            if user.is_deleted:
                raise Exception("User is already soft-deleted.")

            user.soft_delete()
            return user

        except PmsUser.DoesNotExist:
            raise ObjectDoesNotExist(f"User with external_id {self.external_id} does not exist.")
        except Exception as e:
            raise Exception(f"Error: {str(e)}")

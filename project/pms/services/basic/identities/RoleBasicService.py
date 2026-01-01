import uuid
from datetime import datetime
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from pms.models import Role
from django.db import IntegrityError

class RoleBasicService:
    def __init__(self):
        pass
        
    def create_role(
        self,
        name,
        description = "",
        ):
        try:
            role = Role.objects.create(
                name=name,
                description=description
            )

            return role

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error creating role: {str(e)}")
        
    def read_role(self, role_id)->Role:
        role = self._get_role_by_role_id(role_id)
        return role
    
    def read_role_by_name(self, name)->Role:
        role = self._get_role_by_name(name)
        return role
        
    def update_role(
        self,
        role_id,
        name,
        description,
        ):
        try:
            role = self._get_role_by_role_id(role_id)

            if name is not None:
                role.name = name
            if description is not None:
                role.description = description
                
            role.updated_at = datetime.now()

            role.save()
            return role

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error updating role: {str(e)}")
        
    def delete_role(self, role_id):
        try:
            role = self._get_role_by_role_id(role_id)
            role.soft_delete()
            
            return role

        except Exception as e:
            raise Exception(f"Error deleting role: {str(e)}")
        
    def _get_role_by_role_id(self, role_id):
        try:
            role = Role.objects.get(role_id=role_id, deleted_at__isnull=True)
            return role

        except Role.DoesNotExist:
            raise ObjectDoesNotExist(f"Role with id {role_id} does not exist.")
        
    def _get_role_by_name(self, name):
        try:
            role = Role.objects.get(name=name, deleted_at__isnull=True)
            return role

        except Role.DoesNotExist:
            raise ObjectDoesNotExist(f"Role with name {name} does not exist.")
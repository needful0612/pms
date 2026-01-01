from datetime import datetime
from django.db import IntegrityError
from pms.models.permissions import Permission

"""
this service provides basic CRUD operations for Permission entities,
not test for this because i don't intend this to be used directly now.

only serve as a way to add default permissions during setup for now,
but preserve for future use where specifeic permission management is needed.
"""
class PermissionBasicService:
    def __init__(self):
        pass
    
    def create_permission(
        self,
        name: str,
        description: str = "",
        ):
        try:
            permission = Permission.objects.create(
                name=name,
                description=description
            )
            
            return permission

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(str(e))
        
    def read_permission_by_id(self, permission_id):
        permission = self._get_permission_by_permission_id(permission_id)
        return permission
        
    def read_permission_by_name(self, name):
        permission = self._get_permission_by_name(name)
        return permission
    
    def update_permission(
        self,
        permission_id,
        name,
        description,
        ):
        try:
            permission = self.read_permission_by_id(permission_id)

            if name is not None:
                permission.name = name
            if description is not None:
                permission.description = description

            permission.updated_at = datetime.now()
            permission.save()

            return permission

        except Exception as e:
            raise Exception(str(e))
        
    def _get_permission_by_permission_id(self, permission_id):
        try:
            permission = Permission.objects.get(permission_id=permission_id)
            return permission

        except Permission.DoesNotExist:
            raise Exception(f"Permission with id {permission_id} does not exist.")
        
    def _get_permission_by_name(self, name):
        try:
            permission = Permission.objects.get(name=name)
            return permission
        
        except Permission.DoesNotExist:
            raise Exception(f"Permission with name {name} does not exist.")
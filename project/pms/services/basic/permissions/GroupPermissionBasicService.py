from django.db.models import F
from django.db import transaction
from typing import Iterable, List
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from pms.models import Group, Entity
from pms.models.permissions import Permission, GroupPermission

class GroupPermissionBasicService:
    def __init__(self):
        pass
    
    def grant_multiple_permissions_by_name(
        self,
        group: Group,
        permission_names: Iterable[str],
        entity_type: str,
    ) -> List[GroupPermission]:
        """
        Grants a set of permissions to a group for a specific entity type.
        If any permission name is invalid, the entire operation rolls back.
        """
        if entity_type not in dict(Entity.ENTITY_TYPE_CHOICES):
            raise ValueError(f"Invalid entity_type: {entity_type}")
        
        permission_names = set(permission_names)

        with transaction.atomic():
            permissions = list(Permission.objects.filter(name__in=permission_names))
            found_names = {p.name for p in permissions}
            missing_names = permission_names - found_names
            
            if missing_names:
                raise ObjectDoesNotExist(
                    f"Permissions not found: {', '.join(missing_names)}"
                )

            granted_gps = []
            for perm in permissions:
                queryset = GroupPermission.objects.select_for_update().filter(
                    group=group, 
                    permission=perm, 
                    entity_type=entity_type
                )
                
                gp = queryset.filter(deleted_at__isnull=True).first()
                
                if not gp:
                    soft_gp = queryset.filter(deleted_at__isnull=False).first()
                    if soft_gp:
                        soft_gp.deleted_at = None
                        soft_gp.updated_at = timezone.now()
                        soft_gp.save(update_fields=['deleted_at', 'updated_at'])
                        gp = soft_gp
                    else:
                        gp = GroupPermission.objects.create(
                            group=group, 
                            permission=perm, 
                            entity_type=entity_type
                        )
                
                granted_gps.append(gp)
                
            return granted_gps
    
    def grant_group_permission(
        self,
        group: Group,
        permission: Permission,
        entity_type,
    ) -> GroupPermission:
        if entity_type not in dict(Entity.ENTITY_TYPE_CHOICES):
            raise ValueError(f"Invalid entity_type: {entity_type}")
        
        with transaction.atomic():
                queryset = GroupPermission.objects.select_for_update().filter(
                    group=group, permission=permission, entity_type=entity_type
                )
                
                active_gp = queryset.filter(deleted_at__isnull=True).first()
                if active_gp:
                    return active_gp
                
                soft_gp = queryset.filter(deleted_at__isnull=False).first()
                
                if soft_gp:
                    soft_gp.deleted_at = None
                    soft_gp.updated_at = timezone.now()
                    soft_gp.save(update_fields=['deleted_at', 'updated_at'])
                    return soft_gp

                return GroupPermission.objects.create(
                    group=group, permission=permission, entity_type=entity_type
                )
                
    def read_group_permission_by_id(self, group_permission_id: int) -> GroupPermission:
        return self._get_group_permission_by_id(group_permission_id)
    
    def read_permissions_by_group(self, group: Group):
        return self._get_group_permissions_by_group(group)
    
    def read_group_permissions_by_group_flat(self, group: Group):
        return self._get_group_permissions_by_group_flat(group)
    
    def revoke_group_permission(
        self, 
        group: Group, 
        permission: Permission, 
        entity_type: str
    ) -> GroupPermission | None:
        gp = self._get_group_permission_active(group, entity_type, permission)
        
        if gp:
            gp.soft_delete()
            gp.refresh_from_db() 
            
        return gp
    
    def revoke_group_permission_by_name(
        self, 
        group: Group, 
        permission_name: str, 
        entity_type: str
    ) -> GroupPermission:
        """Revokes a specific permission by its name."""
        with transaction.atomic():
            try:
                gp = GroupPermission.objects.select_for_update().get(
                    group=group,
                    entity_type=entity_type,
                    permission__name=permission_name,
                    deleted_at__isnull=True
                )
                gp.soft_delete()
                return gp
            except GroupPermission.DoesNotExist:
                raise ObjectDoesNotExist(f"Active group permission '{permission_name}' not found.")

    def revoke_multiple_group_permissions_by_name(
        self,
        group: Group,
        permission_names: Iterable[str],
        entity_type: str,
    ) -> List[GroupPermission]:
        """Revokes multiple permissions for a group at once."""
        with transaction.atomic():
            targets = GroupPermission.objects.select_for_update().filter(
                group=group,
                entity_type=entity_type,
                permission__name__in=permission_names,
                deleted_at__isnull=True
            )
            
            revoked_list = []
            now = timezone.now()
            for gp in targets:
                gp.deleted_at = now
                gp.save(update_fields=['deleted_at', 'updated_at'])
                revoked_list.append(gp)
            
            return revoked_list
    
    # ---- Private Methods -----
    
    def _get_group_permission_by_id(self, group_permission_id: int) -> GroupPermission:
        return GroupPermission.objects.get(group_permission_id=group_permission_id, deleted_at__isnull=True)
    
    def _get_group_permissions_by_group(self, group: Group):
        return GroupPermission.objects.filter(group=group, deleted_at__isnull=True)
    
    def _get_group_permissions_by_group_flat(self, group: Group):
        return GroupPermission.objects.filter(
            group=group, deleted_at__isnull=True
        ).values(
            'entity_type',
            perm=F('permission__name'),
        )
        
    def _get_group_permission_active(
        self,
        group: Group,
        entity_type,
        permission: Permission
    ) -> GroupPermission | None:
        try:
            return GroupPermission.objects.get(
                group=group,
                entity_type=entity_type,
                permission=permission,
                deleted_at__isnull=True
            )
        except GroupPermission.DoesNotExist:
            return None
from datetime import datetime
from typing import List
from django.db.models import F
from django.db import transaction
from typing import Iterable
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from pms.models import Role, Entity
from pms.models.permissions import Permission, RolePermission
from pms.models import Permission

class RolePermissionBasicService:
    def __init__(self):
        pass
    
    def grant_multiple_permissions_by_name(
        self,
        role: Role,
        permission_names: Iterable[str],
        entity_type: str,
    ) -> List[RolePermission]:
        """
        Grants a set of permissions to a role for a specific entity type.
        If any permission name does not exist, the entire transaction rolls back.
        """
        entity_type = self._check_entity_type_valid(entity_type)
        permission_names = set(permission_names)
        
        with transaction.atomic():
            permissions = list(Permission.objects.filter(name__in=permission_names))
            
            found = {p.name for p in permissions}
            missing = permission_names - found
            
            if missing:
                raise ObjectDoesNotExist(
                f"Cannot grant permissions. These names do not exist: {', '.join(missing)}"
            )
                
            results = []
            for perm in permissions:
                queryset = RolePermission.objects.select_for_update().filter(
                    role=role, 
                    permission=perm, 
                    entity_type=entity_type
                )
                
                active_rp = queryset.filter(deleted_at__isnull=True).first()
                if active_rp:
                    results.append(active_rp)
                    continue
                
                soft_rp = queryset.filter(deleted_at__isnull=False).first()
                if soft_rp:
                    soft_rp.deleted_at = None
                    soft_rp.updated_at = datetime.now()
                    soft_rp.save(update_fields=['deleted_at', 'updated_at'])
                    results.append(soft_rp)
                else:
                    new_rp = RolePermission.objects.create(
                        role=role, 
                        permission=perm, 
                        entity_type=entity_type
                    )
                    results.append(new_rp)

        return results

    def grant_role_permission(
        self,
        role: Role,
        permission: Permission,
        entity_type: str,
    ) -> RolePermission:
        entity_type = self._check_entity_type_valid(entity_type)

        with transaction.atomic():
                queryset = RolePermission.objects.select_for_update().filter(
                    role=role, permission=permission, entity_type=entity_type
                )
                
                active_rp = queryset.filter(deleted_at__isnull=True).first()
                if active_rp:
                    return active_rp
                
                soft_rp = queryset.filter(deleted_at__isnull=False).first()
                
                if soft_rp:
                    soft_rp.deleted_at = None
                    soft_rp.save(update_fields=['deleted_at', 'updated_at'])
                    return soft_rp

                return RolePermission.objects.create(
                    role=role, permission=permission, entity_type=entity_type
                )

    def read_role_permission_by_id(self, role_permission_id: int) -> RolePermission:
        return self._get_permission_by_id(role_permission_id)

    def read_role_permission_by_role_and_entity(
        self,
        role: Role,
        entity_type: str,
    ) -> RolePermission:
        return self._get_permission_by_role_and_entity_type(role, entity_type)
    
    def read_flat_role_permissions_by_role_flat(self, role: Role):
        return self._get_permissions_by_role_flat(role)

    def revoke_role_permission_by_name(
        self, 
        role: Role, 
        permission_name: str, 
        entity_type: str
    ) -> RolePermission:
        entity_type = self._check_entity_type_valid(entity_type)
        with transaction.atomic():
            try:
                rp = RolePermission.objects.select_for_update().get(
                    role=role,
                    entity_type=entity_type,
                    permission__name=permission_name,
                    deleted_at__isnull=True
                )
                rp.soft_delete()
                return rp
            except RolePermission.DoesNotExist:
                raise ObjectDoesNotExist(f"Active permission '{permission_name}' not found.")

    def revoke_multiple_role_permissions_by_name(
        self,
        role: Role,
        permission_names: Iterable[str],
        entity_type: str,
    ) -> List[RolePermission]:
        entity_type = self._check_entity_type_valid(entity_type)
        with transaction.atomic():
            targets = RolePermission.objects.select_for_update().filter(
                role=role,
                entity_type=entity_type,
                permission__name__in=permission_names,
                deleted_at__isnull=True
            )
            revoked = []
            now = timezone.now()
            for rp in targets:
                rp.deleted_at = now
                rp.save(update_fields=['deleted_at', 'updated_at'])
                revoked.append(rp)
            return revoked

    # ---- Private Methods -----
    def _get_permission_by_id(self, role_permission_id: int) -> RolePermission:
        return RolePermission.objects.get(role_permission_id=role_permission_id, deleted_at__isnull=True)

    def _get_permission_by_role_and_entity_type(
        self,
        role: Role,
        entity_type: str,
    ) -> RolePermission:
        entity_type = self._check_entity_type_valid(entity_type)
        return RolePermission.objects.get(role=role, entity_type=entity_type, deleted_at__isnull=True)

    def _get_permissions_by_role_flat(self, role: Role):
        return RolePermission.objects.filter(
            role=role, 
            deleted_at__isnull=True
        ).values(
            'entity_type',
            perm=F('permission__name'),
        )
    
    def _check_entity_type_valid(self, entity_type: str) -> str:
        valid_types = [choice[0] for choice in Entity.ENTITY_TYPE_CHOICES]
        if entity_type not in valid_types:
            raise ValueError(f"Invalid entity type: {entity_type}. Valid types are: {valid_types}")
        return entity_type
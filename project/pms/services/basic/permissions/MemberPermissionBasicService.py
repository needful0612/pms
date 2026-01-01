from django.db import transaction
from django.db.models import F
from typing import Iterable, List
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from pms.models import PmsUser, Entity
from pms.models.identities import ProjectMember
from pms.models.permissions import Permission, MemberPermission

class MemberPermissionBasicService:
    def __init__(self):
        pass
    
    def grant_multiple_permissions_by_name(
        self,
        member: ProjectMember,
        permission_names: Iterable[str],
        entity: Entity,
    ) -> List[MemberPermission]:
        """
        Grants a set of permissions to a project member for a specific entity.
        Ensures all permissions exist before granting; otherwise, rolls back.
        """
        permission_names = set(permission_names)

        with transaction.atomic():
            permissions = list(Permission.objects.filter(name__in=permission_names))
            found_names = {p.name for p in permissions}
            missing_names = permission_names - found_names
            
            if missing_names:
                raise ObjectDoesNotExist(
                    f"Invalid permissions requested: {', '.join(missing_names)}"
                )

            granted_mps = []
            for perm in permissions:
                queryset = MemberPermission.objects.select_for_update().filter(
                    member=member, 
                    permission=perm, 
                    entity=entity
                )
                
                mp = queryset.filter(deleted_at__isnull=True).first()
                
                if not mp:
                    soft_mp = queryset.filter(deleted_at__isnull=False).first()
                    if soft_mp:
                        soft_mp.deleted_at = None
                        soft_mp.updated_at = timezone.now()
                        soft_mp.save(update_fields=['deleted_at', 'updated_at'])
                        mp = soft_mp
                    else:
                        mp = MemberPermission.objects.create(
                            member=member, 
                            permission=perm, 
                            entity=entity
                        )
                
                granted_mps.append(mp)
                
            return granted_mps
    
    def grant_member_permission(
        self,
        member: ProjectMember,
        permission: Permission,
        entity: Entity,
    ) -> MemberPermission:
        with transaction.atomic():
                queryset = MemberPermission.objects.select_for_update().filter(
                    member=member, permission=permission, entity=entity
                )
                
                active_mp = queryset.filter(deleted_at__isnull=True).first()
                if active_mp:
                    return active_mp
                
                soft_mp = queryset.filter(deleted_at__isnull=False).first()
                
                if soft_mp:
                    soft_mp.deleted_at = None
                    soft_mp.save(update_fields=['deleted_at', 'updated_at'])
                    return soft_mp

                return MemberPermission.objects.create(
                    member=member, permission=permission, entity=entity
                )
                
    def read_member_permission_by_id(self, member_permission_id) -> MemberPermission:
        return self._get_member_permission_by_id(member_permission_id)
    
    def read_member_permissions_by_member_and_entity(
        self,
        member: ProjectMember,
        entity: Entity,
    ) -> MemberPermission:
        return self._get_member_permissions_by_member_and_entity(member, entity)
    
    def read_member_permissions_by_member(self, member: ProjectMember):
        return self._get_member_permissions_by_member(member)
    
    def read_member_permissions_by_member_flat(self, member: ProjectMember):
        return self._get_member_permissions_by_member_flat(member)
    
    def revoke_multiple_member_permissions_by_name(
        self,
        member: ProjectMember,
        permission_names: Iterable[str],
        entity: Entity,
    ) -> List[MemberPermission]:
        """
        Soft-deletes specific permissions for a member on a specific entity.
        """
        with transaction.atomic():
            targets = MemberPermission.objects.select_for_update().filter(
                member=member,
                entity=entity,
                permission__name__in=permission_names,
                deleted_at__isnull=True
            )

            revoked_list = []
            now = timezone.now()

            for mp in targets:
                mp.deleted_at = now
                mp.save(update_fields=['deleted_at', 'updated_at'])
                revoked_list.append(mp)

            return revoked_list

    def revoke_all_member_permissions_for_entity(
        self, 
        member: ProjectMember, 
        entity: Entity
    ) -> int:
        """
        Revokes every active permission a member has for a specific entity.
        Returns the count of revoked permissions.
        """
        return MemberPermission.objects.filter(
            member=member,
            entity=entity,
            deleted_at__isnull=True
        ).update(deleted_at=timezone.now(), updated_at=timezone.now())
        
    def revoke_member_permission_by_name(
        self, 
        member: ProjectMember, 
        permission_name: str, 
        entity: Entity
    ) -> MemberPermission:
        """
        Revokes a specific permission (by name) for a member on a specific entity.
        Throws ObjectDoesNotExist if the active permission is not found.
        """
        with transaction.atomic():
            try:
                mp = MemberPermission.objects.select_for_update().get(
                    member=member,
                    entity=entity,
                    permission__name=permission_name,
                    deleted_at__isnull=True
                )
                
                mp.soft_delete()
                return mp
                
            except MemberPermission.DoesNotExist:
                raise ObjectDoesNotExist(
                    f"No active permission '{permission_name}' found for this member and entity."
                )
    
    def revoke_member_permission(
        self, 
        member: ProjectMember, 
        permission: Permission, 
        entity: Entity
    ) -> MemberPermission:
        """
        Revokes a specific permission (by object) for a member on a specific entity.
        """
        with transaction.atomic():
            mp = MemberPermission.objects.select_for_update().filter(
                member=member,
                entity=entity,
                permission=permission,
                deleted_at__isnull=True
            ).first()

            if not mp:
                raise ObjectDoesNotExist("Target permission is already inactive or does not exist.")

            mp.soft_delete()
            return mp
    
    #---- Private Methods -----
    
    def _get_member_permission_by_id(self, member_permission_id) -> MemberPermission:
        return MemberPermission.objects.get(member_permission_id=member_permission_id, deleted_at__isnull=True)
    
    def _get_member_permissions_by_member_and_entity(
        self,
        member: ProjectMember,
        entity: Entity,
    ) -> MemberPermission:
        return MemberPermission.objects.get(member=member, entity=entity, deleted_at__isnull=True)
    
    def _get_member_permissions_by_member_and_entity_and(
        self,
        member: ProjectMember,
        entity: Entity,
    ) -> MemberPermission:
        return MemberPermission.objects.get(member=member, entity=entity, deleted_at__isnull=True)
    
    def _get_member_permissions_by_member(self, member: ProjectMember):
        return MemberPermission.objects.filter(member=member, deleted_at__isnull=True)
    
    def _get_member_permissions_by_member_flat(self, member: ProjectMember):
        return MemberPermission.objects.filter(
            member=member, 
            deleted_at__isnull=True
        ).annotate(
            entity_type=F("entity__entity_type"),
            perm=F("permission__name")
        ).values(
            "entity_type", "entity_id", "perm"
        )
from django.db import models
from django.utils import timezone
from django.db.models import Q

from pms.models import Entity, Role, ProjectMember, Group

class Permission(models.Model):
    """
    Atomic permission that can be assigned to roles, groups, or members for a specific entity
    """
    permission_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
    
    class Meta:
        db_table = "pms_permission"
        indexes = [
            models.Index(fields=['name'])
        ]
    
class RolePermission(models.Model):
    """
    generic permission => permission on entity_type for a Role
    """
    role_permission_id = models.AutoField(primary_key=True)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
    entity_type = models.CharField(
        max_length=20,
        choices=Entity.ENTITY_TYPE_CHOICES,
        default='project',
        verbose_name="Entity Type Granted"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def soft_delete(self):
        # add permission logging here?
        self.deleted_at = timezone.now()
        self.save()
    
    class Meta:
        db_table = "pms_permission_role"
        
        constraints = [
            models.UniqueConstraint(
                fields=['role', 'permission', 'entity_type'],
                name='uniq_role_perm_entity_active',
                condition=Q(deleted_at__isnull=True)
            )
        ]
        
        indexes = [
            models.Index(fields=['role', 'entity_type']),
            models.Index(fields=['deleted_at']),
            models.Index(fields=['role', 'deleted_at']),
        ]

class GroupPermission(models.Model):
    """
    user defined group permission => bulk permission assignment to a Group for a specific Entity
    """
    group_permission_id = models.AutoField(primary_key=True)
    group = models.ForeignKey(Group, on_delete=models.CASCADE)
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
    entity_type = models.CharField(
        max_length=20,
        choices=Entity.ENTITY_TYPE_CHOICES,
        default='project',
        verbose_name="Entity Type Granted"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def soft_delete(self):
        # add permission logging here?
        self.deleted_at = timezone.now()
        self.save()
    
    class Meta:
        db_table = "pms_permission_group"
        
        constraints = [
            models.UniqueConstraint(
                fields=['group', 'permission', 'entity_type'],
                name='uniq_group_perm_entity_active',
                condition=Q(deleted_at__isnull=True)
            )
        ]
        
        indexes = [
            models.Index(fields=['group', 'entity_type']),
            models.Index(fields=['deleted_at']),
            models.Index(fields=['group', 'deleted_at']),
        ]


class MemberPermission(models.Model):
    """
    Permission overrides for a specific ProjectMember => highest priority
    """
    member_permission_id = models.AutoField(primary_key=True)
    member = models.ForeignKey(ProjectMember, on_delete=models.CASCADE)
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
    entity = models.ForeignKey(Entity, on_delete=models.CASCADE)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.member.user}_can_{self.permission}_{self.entity.entity_type}"
    
    def soft_delete(self):
        # add permission logging here?
        self.deleted_at = timezone.now()
        self.save()

    class Meta:
        db_table = "pms_permission_member"
        
        constraints = [
            models.UniqueConstraint(
                fields=['member', 'permission', 'entity'],
                name='uniq_member_perm_entity_active',
                condition=Q(deleted_at__isnull=True)
            )
        ]
        
        indexes = [
            models.Index(fields=['member', 'entity']),
            models.Index(fields=['deleted_at']),
            models.Index(fields=['member', 'deleted_at']),
        ]
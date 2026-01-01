import uuid
from django.db import models
from django.utils import timezone

from pms.models.entities import Project, PmsUser

class Role(models.Model):
    role_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
        
    def __str__(self):
        return self.name
    
    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save()
    
    class Meta:
            db_table = "pms_role"

"""
this table involve many relastionships
between users, roles, projects
so we use uuid as primary key
for easier management
"""            
class ProjectMember(models.Model):
    project_member_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(PmsUser, on_delete=models.CASCADE)
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, blank=True)
    
    project_alias = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.user} in project {self.project.entity.name}"

    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save()
        
    @property
    def effective_name(self):
        return self.project_alias if self.project_alias is not None else self.user.display_name
    
    class Meta:
        unique_together = ('project', 'user')
        db_table = "pms_project_member"
        indexes = [
            models.Index(fields=['project', 'role']),
            models.Index(fields=['project', 'user']),
            models.Index(fields=['user']),
            models.Index(fields=['project_member_id']),
        ]


class Group(models.Model):
    group_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, null=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return self.name
    
    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save()
    
    class Meta:
        db_table = "pms_group"
        indexes = [
            models.Index(fields=['project']),
            models.Index(fields=['name'])
        ]

class GroupMember(models.Model):
    group_member_id = models.AutoField(primary_key=True)
    group = models.ForeignKey(Group, on_delete=models.CASCADE)
    member = models.ForeignKey(ProjectMember, on_delete=models.CASCADE)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.member} in {self.group}"
    
    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save()
        
    class Meta:
        unique_together = ('group', 'member')
        db_table = "pms_group_member"
        indexes = [
            models.Index(fields=['member']),
            models.Index(fields=['group'])
        ]

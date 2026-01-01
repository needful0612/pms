from datetime import datetime
from django.core.exceptions import ObjectDoesNotExist
from pms.models import Group, ProjectMember,GroupMember
from pms.models import Project
from django.db import IntegrityError

class GroupMemberBasicService:
    def __init__(self):
        pass
    
    def create_group_member(
        self,
        group: Group,
        member: ProjectMember,
        ):
        try:
            group_member = GroupMember.objects.create(
                group=group,
                member=member
            )

            return group_member

        except IntegrityError as e:
            raise Exception(str(e))
        except Exception as e:
            raise Exception(str(e))
        
    def read_group_member_by_group_member_id(self, group_member_id):
        try:
            group_member = self._get_group_member_by_group_memeber_id(group_member_id)
            return group_member

        except Exception as e:
            raise Exception(str(e))

        
    def read_group_member_by_member(self, member: ProjectMember):
        try:
            group_member = self._get_group_member_by_member(member)
            return group_member

        except Exception as e:
            raise Exception(str(e))
        
    def read_group_by_member_and_project(self, member: ProjectMember, project: Project):
        try:
            group = self._get_group_by_member_and_project(member, project)
            return group

        except Exception as e:
            raise Exception(str(e))
            
    def read_group_members_by_group(self, group: Group):
        try:
            group_members = self._get_group_memebers_by_group(group)
            return group_members

        except Exception as e:
            raise Exception(str(e))
    """
    change member group
    """
    def update_group_member(
        self,
        group,
        member,
        ):
        try:
            group_memeber = self._get_group_member_by_member(member)
            if group is not None:
                group_memeber.group = group
            group_memeber.updated_at = datetime.now()
            
            group_memeber.save()
            return group_memeber
        
        except IntegrityError as e:
            raise Exception(str(e))
        except Exception as e:
            raise Exception(str(e))
    
    def delete_group_member(self, group_member_id):
        try:
            group_member = self._get_group_member_by_group_memeber_id(group_member_id)
            group_member.soft_delete()
            return group_member

        except Exception as e:
            raise Exception(str(e))
        
        
    #--- private methods ---
        
    def _get_group_member_by_group_memeber_id(self, group_member_id):
        try:
            group_member = GroupMember.objects.get(group_member_id=group_member_id)
            return group_member

        except ObjectDoesNotExist:
            raise Exception(f"GroupMember with id {group_member_id} does not exist.")
        
    def _get_group_member_by_member(self, member: ProjectMember):
        try:
            group_member = GroupMember.objects.get(member=member)
            return group_member

        except ObjectDoesNotExist:
            raise Exception(f"No Group found for member {member}.")
        
    def _get_group_by_member_and_project(self, member: ProjectMember, project: Project):
        try:
            group = Group.objects.get(
                project=project,
                groupmember__member=member
            )
            return group

        except ObjectDoesNotExist:
            raise Exception(f"No Group found for member {member} in project {project}.")
        
    def _get_group_memebers_by_group(self, group: Group):
        try:
            group_members = GroupMember.objects.filter(group=group)
            return group_members

        except ObjectDoesNotExist:
            raise Exception(f"No GroupMembers found for group {group}.")
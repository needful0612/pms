from datetime import datetime
from django.core.exceptions import ObjectDoesNotExist
from pms.models import ProjectMember, Project, PmsUser, Role 
from django.db import IntegrityError

class ProjectMemberBasicService:
    def __init__(self):
        pass
    
    def create_project_member(
        self,
        user: PmsUser,
        project: Project,
        role: Role| None = None,
        ):
        try:
            project_member = ProjectMember.objects.create(
                user=user,
                project=project,
                role=role
            )

            return project_member

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error creating project member: {str(e)}")
        
    def read_project_member_by_project_member_id(self, project_member_id):
        try:
            project_member = self._get_project_member_by_project_member_id(project_member_id)
            return project_member

        except Exception as e:
            raise Exception(f"Error reading project member: {str(e)}")
        
    def read_project_member_by_user_and_project(self, user: PmsUser, project: Project):
        try:
            project_member = self._get_project_member_by_user_and_project(user, project)
            return project_member

        except Exception as e:
            raise Exception(f"Error reading project member: {str(e)}")
        
    def read_project_members_by_project(self, project: Project):
        try:
            project_members = self._get_project_members_by_project(project)
            return project_members

        except Exception as e:
            raise Exception(f"Error reading project members for project {project}: {str(e)}")
        
    def read_users_by_project_and_role(self, project: Project, role: Role):
        try:
            users = self._get_users_by_project_and_role(project, role)
            return users

        except Exception as e:
            raise Exception(f"Error reading users for project {project} and role {role}: {str(e)}")
        
    def update_project_member(
        self,
        project_member_id,
        new_project_alias,
        role: Role| None = None
        ):
        try:
            project_member = self._get_project_member_by_project_member_id(project_member_id)

            if role is not None:
                project_member.role = role
                
            if new_project_alias is not None and new_project_alias != project_member.project_alias:
                project_member.project_alias = new_project_alias
            
            project_member.updated_at = datetime.now()

            project_member.save()
            
            return project_member

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error updating project member: {str(e)}")
        
    def delete_project_member(self, project_member_id):
        try:
            project_member = self._get_project_member_by_project_member_id(project_member_id)
            project_member.soft_delete()
            
            return project_member

        except Exception as e:
            raise Exception(f"Error deleting project member: {str(e)}")
        
    #--- private methods ---
    
    def _get_project_member_by_project_member_id(self, project_member_id):
        try:
            project_member = ProjectMember.objects.get(project_member_id=project_member_id, deleted_at__isnull=True)
            return project_member

        except ProjectMember.DoesNotExist:
            raise ObjectDoesNotExist(f"ProjectMember with id {project_member_id} does not exist.")
        except Exception as e:
            raise Exception(f"Error retrieving project member: {str(e)}")
        
    def _get_project_member_by_user_and_project(self, user: PmsUser, project: Project):
        try:
            project_member = ProjectMember.objects.get(user=user, project=project, deleted_at__isnull=True)
            return project_member

        except ProjectMember.DoesNotExist:
            raise ObjectDoesNotExist(f"ProjectMember for user {user} in project {project} does not exist.")
        except Exception as e:
            raise Exception(f"Error retrieving project member: {str(e)}")
        
    def _get_project_members_by_project(self, project: Project):
        try:
            project_members = ProjectMember.objects.filter(project=project, deleted_at__isnull=True)
            return project_members
        
        except ProjectMember.DoesNotExist:
            raise ObjectDoesNotExist(f"No ProjectMembers found for project {project}.")
        except Exception as e:
            raise Exception(f"Error retrieving project members for project {project}: {str(e)}")
        
            
    def _get_users_by_project_and_role(self, project: Project, role: Role):
        try:
            project_members = ProjectMember.objects.filter(project=project, role=role, deleted_at__isnull=True)
            users = [pm.user for pm in project_members]
            return users
        
        except ProjectMember.DoesNotExist:
            raise ObjectDoesNotExist(f"No ProjectMembers found for project {project} with role {role}.")
        except Exception as e:
            raise Exception(f"Error retrieving users for project {project} and role {role}: {str(e)}")
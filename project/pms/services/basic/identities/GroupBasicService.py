import uuid
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from pms.models import Project, Group
from django.db import IntegrityError

class GroupBasicService:
    def __init__(self):
        pass
    
    def create_group(
        self,
        name,
        description,
        project: Project,
        ):
        try:
            group = Group.objects.create(
                name=name,
                description=description,
                project=project
            )

            return group

        except Project.DoesNotExist:
            raise ObjectDoesNotExist(f"Project {project} does not exist.")
        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error creating group: {str(e)}")
        
    def read_group(self, group_id):
        try:
            group = self._get_group_by_group_id(group_id)
            return group

        except Exception as e:
            raise Exception(f"Error reading group: {str(e)}")
    
    def update_group(
        self,
        group_id,
        name,
        description,
        ):
        try:
            group = self._get_group_by_group_id(group_id)

            if name is not None:
                group.name = name
            if description is not None:
                group.description = description
            group.updated_at = timezone.now()

            group.save()
            return group

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error updating group: {str(e)}")
        
    def delete_group(self, group_id):
        try:
            group = self._get_group_by_group_id(group_id)
            group.soft_delete()
            
            return group
        
        except Exception as e:
            raise Exception(f"Error deleting group: {str(e)}")
        
    def _get_group_by_group_id(self, group_id):
        try:
            group = Group.objects.get(group_id=group_id, deleted_at__isnull=True)
            return group

        except Group.DoesNotExist:
            raise ObjectDoesNotExist(f"Group with id {group_id} does not exist.")
        except Exception as e:
            raise Exception(f"Error retrieving group: {str(e)}")
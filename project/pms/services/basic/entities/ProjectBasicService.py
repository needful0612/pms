from datetime import date
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from pms.models import Project, Entity, PmsUser
from django.db import transaction, IntegrityError

class ProjectBasicService:
    def __init__(
        self,
        acting_user: PmsUser,
    ):
        self.acting_user = acting_user
        
    """
    basic crud ops
    """
    @transaction.atomic
    def create_project(
        self,
        name,
        description,
        estimate_time: int, #hours
        start_date: date | None,
        end_date: date | None,
        ):

        if start_date and end_date and start_date > end_date:
            raise ValidationError("The start date cannot be later than the end date.")
        
        duplicate_exists = Entity.objects.filter(
            owner=self.acting_user,
            name=name,
            entity_type='project',
            deleted_at__isnull=True
        ).exists()
        
        if duplicate_exists:
            raise ValidationError(f"There's already have an active project named '{name}'.")

        try:
            entity = Entity.objects.create(
                entity_type='project',
                name=name,
                description=description,
                owner=self.acting_user
            )

            project = Project.objects.create(
                entity=entity,
                estimate_time=estimate_time,
                start_date=start_date,
                end_date=end_date
            )

            return project

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error creating project: {str(e)}")
        
    def read_project(self, project_id):
        try:
            project = self._get_project_base_on_project_id(project_id)
            
            return project

        except Exception as e:
            raise Exception(f"Error reading project: {str(e)}")
        

    
    @transaction.atomic
    def update_project(self, project_id, **kwargs):
        try:
            project = self._get_project_base_on_project_id(project_id)
            
            entity_fields = ['name', 'description']
            project_fields = ['status', 'start_date', 'end_date', 'estimate_time']
            
            for key in kwargs:
                if key not in entity_fields + project_fields:
                    raise Exception(f"Invalid field for update: {key}")
            
            entity_updated = False
            
            for key in entity_fields:
                if key in kwargs:
                    setattr(project.entity, key, kwargs.pop(key))
                    entity_updated = True
            
            if entity_updated:
                project.entity.updated_at = timezone.now()
                project.entity.save()

            project_updated = False
            
            for key in project_fields:
                if key in kwargs:
                    setattr(project, key, kwargs.pop(key))
                    project_updated = True

            if project_updated:
                project.save()

            return project

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(str(e))
            
    @transaction.atomic
    def update_project_status(self, project_id, new_status: str):
        try:
            project = self._get_project_base_on_project_id(project_id)
            
            if new_status not in dict(Project.STATUS_CHOICES):
                raise ValueError(f"Invalid status: {new_status}")

            project.status = new_status
            project.entity.updated_at = timezone.now()
            project.entity.save()
            project.save()

            return project

        except Exception as e:
            raise Exception(str(e))    
    
    @transaction.atomic    
    def archive_project(self, project_id):
        try:
            project = self._get_project_base_on_project_id(project_id)
            
            if not project.entity.is_active:
                raise Exception("Project is already archived.")

            project.entity.is_active = False
            project.entity.updated_at = timezone.now()
            project.entity.save()
            project.save()

            return project

        except Exception as e:
            raise Exception(str(e))
    
    @transaction.atomic    
    def restore_project(self, project_id):
        try:
            project = self._get_project_base_on_project_id(project_id)
            
            if project.entity.is_active:
                raise Exception("Project is already active.")

            project.entity.is_active = True
            project.entity.updated_at = timezone.now()
            project.entity.save()
            project.save()

            return project

        except Exception as e:
            raise Exception(str(e))
      
    def delete_project(self, project_id):
        try:
            project = self._get_project_base_on_project_id(project_id)
            
            project.entity.soft_delete()

            return project

        except Exception as e:
            raise Exception(str(e))
        
    # def _get_project_by_project_name
    
    def _get_project_base_on_project_id(self, project_id):
        try:
            project = Project.objects.select_related('entity').get(entity_id=project_id, entity__deleted_at__isnull=True)
            return project
        except Project.DoesNotExist:
            raise ObjectDoesNotExist(f"Project with id {project_id} does not exist.")
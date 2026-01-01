import uuid
from datetime import date
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from pms.models import Project, Phase, Entity, PmsUser
from django.db import transaction, IntegrityError

class PhaseBasicService:
    def __init__(
        self,
        acting_user: PmsUser,
    ):
        self.acting_user = acting_user
        
    """
    basic crud ops
    """
    @transaction.atomic
    def create_phase(
        self,
        name,
        description,
        project: Project,
        start_date: date,
        end_date: date,
        estimate_time: int,
        ):

        if start_date and end_date:
            if start_date > end_date:
                raise ValidationError("The start date cannot be later than the end date.")
            
            if project.start_date and project.end_date and (start_date < project.start_date or end_date > project.end_date):
                raise ValidationError(
                    f"Phase dates must be within the project range: "
                    f"{project.start_date} to {project.end_date}"
                )
            
        duplicate_exists = Phase.objects.filter(
            entity__name=name,
            entity__entity_type='phase',
            project=project,
            entity__deleted_at__isnull=True
        ).exists()

        if duplicate_exists:
            raise ValidationError(f"There's already have a phase named '{name}' in this project.")
        
        try:
            entity = Entity.objects.create(
                entity_type='phase',
                name=name,
                description=description,
                owner=self.acting_user
            )

            phase = Phase.objects.create(
                entity=entity,
                project=project,
                start_date=start_date,
                end_date=end_date,
                estimate_time=estimate_time
            )

            return phase

        except Exception as e:
            raise Exception(f"Error creating phase: {str(e)}")

    def read_phase(self, phase_id):
        try:
            phase = self._get_phase_base_on_phase_id(phase_id)
                        
            return phase

        except Exception as e:
            raise Exception(str(e))
        
    @transaction.atomic
    def update_phase(self, phase_id, **kwargs):
        try:
            phase = self._get_phase_base_on_phase_id(phase_id)
                        
            for key, value in kwargs.items():
                if hasattr(phase, key):
                    setattr(phase, key, value)
                elif hasattr(phase.entity, key):
                    setattr(phase.entity, key, value)
                else:
                    raise AttributeError(f"{key} is not a valid attribute of Phase or Entity.")

            phase.entity.save()
            phase.save()

            return phase

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error updating phase: {str(e)}")
        
    @transaction.atomic
    def update_phase_status(self, phase_id, new_status: str):
        try:
            phase = self._get_phase_base_on_phase_id(phase_id)
                        
            if new_status not in dict(Project.STATUS_CHOICES):
                raise ValueError(f"Invalid status: {new_status}")

            phase.status = new_status
            phase.entity.updated_at = timezone.now()
            phase.entity.save()
            phase.save()

            return phase

        except Exception as e:
            raise Exception(f"Error updating phase status: {str(e)}")
        
    @transaction.atomic
    def archive_phase(self, phase_id):
        try:
            phase = self._get_phase_base_on_phase_id(phase_id)
                        
            phase.status = 'archived'
            phase.entity.updated_at = timezone.now()
            phase.entity.save()
            phase.save()

            return phase

        except Exception as e:
            raise Exception(f"Error archiving phase: {str(e)}")
        
    @transaction.atomic
    def restore_phase(self, phase_id):
        try:
            phase = self._get_phase_base_on_phase_id(phase_id)
            
            phase.entity.is_active = True
            phase.entity.updated_at = timezone.now()
            phase.entity.save()
            phase.save()

            return phase

        except Exception as e:
            raise Exception(f"Error restoring phase: {str(e)}")
        
    def delete_phase(self, phase_id):
        try:
            phase = self._get_phase_base_on_phase_id(phase_id)
            
            phase.entity.soft_delete()

            return phase

        except Exception as e:
            raise Exception(f"Error deleting phase: {str(e)}")
    
    def _get_phase_base_on_phase_id(self, phase_id):
        try:
            phase = Phase.objects.select_related('entity').get(entity_id=phase_id, entity__deleted_at__isnull=True)
            return phase
        except Phase.DoesNotExist:
            raise ObjectDoesNotExist(f"Phase with id {phase_id} does not exist or is deleted.")
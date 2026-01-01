import uuid
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from pms.models import Phase, Task, Entity, PmsUser
from django.db import transaction, IntegrityError
from typing import Dict, Any

class TaskBasicService:
    def __init__(
        self,
        acting_user: PmsUser,
    ):
        self.acting_user = acting_user
        
    """
    basic crud ops
    """
    @transaction.atomic
    def create_task(
        self,
        name: str,
        description: str,
        phase: Phase,
        start_date,
        end_date,
        estimate_time: int,
        ):

        if start_date and end_date:
            if start_date > end_date:
                raise ValidationError("The start date cannot be later than the end date.")
            
            if phase.start_date and phase.end_date and (start_date < phase.start_date or end_date > phase.end_date):
                raise ValidationError(
                    f"Phase dates must be within the project range: "
                    f"{phase.start_date} to {phase.end_date}"
                )

        try:
            entity = Entity.objects.create(
                entity_type='task',
                name=name,
                description=description,
                owner=self.acting_user
            )

            task = Task.objects.create(
                entity=entity,
                phase=phase,
                start_date=start_date,
                end_date=end_date,
                estimate_time=estimate_time,
            )

            return task

        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error creating task: {str(e)}")

    def read_task(self, task_id):
        try:
            task = self._get_task_base_on_task_id(task_id)
            
            return task

        except Task.DoesNotExist:
            raise ObjectDoesNotExist(f"Task with id {task_id} does not exist.")
        except Exception as e:
            raise Exception(f"Error reading task: {str(e)}")
        
    @transaction.atomic
    def update_task(self, task_id, **kwargs):
        try:
            task = self._get_task_base_on_task_id(task_id)
            
            for key, value in kwargs.items():
                if hasattr(task, key):
                    setattr(task, key, value)
                elif hasattr(task.entity, key):
                    setattr(task.entity, key, value)
                else:
                    raise AttributeError(f"{key} is not a valid attribute of Phase or Entity.")
            task.entity.updated_at = timezone.now()
            task.entity.save()
            task.save()

            return task

        except Task.DoesNotExist:
            raise ObjectDoesNotExist(f"Task with id {task_id} does not exist.")
        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error updating task: {str(e)}")
        
    @transaction.atomic
    def update_task_status(self, task_id, new_status: str):
        try:
            if new_status not in dict(Task.STATUS_CHOICES):
                raise ValueError(f"Invalid status: {new_status}")
            
            task = self._get_task_base_on_task_id(task_id)
            
            task.status = new_status
            task.entity.updated_at = timezone.now()
            task.entity.save()
            task.save()
            return task

        except Task.DoesNotExist:
            raise ObjectDoesNotExist(f"Task with id {task_id} does not exist.")
        except IntegrityError as e:
            raise Exception(f"Database Integrity Error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error updating task status: {str(e)}")
        
    @transaction.atomic
    def archive_task(self, task_id):
        try:
            task = self._get_task_base_on_task_id(task_id)
            
            if task.entity.is_deleted:
                raise Exception("Task is already archived.")

            task.entity.is_active = False
            task.entity.updated_at = timezone.now()
            task.entity.save()
            task.save()

            return task

        except Task.DoesNotExist:
            raise ObjectDoesNotExist(f"Task with id {task_id} does not exist.")
        except Exception as e:
            raise Exception(f"Error archiving task: {str(e)}")
        
    @transaction.atomic
    def restore_task(self, task_id):
        try:
            task = self._get_task_base_on_task_id(task_id)
            
            if task.entity.is_active:
                raise Exception("Task is already active.")

            task.entity.is_active = True
            task.entity.updated_at = timezone.now()
            task.entity.save()
            task.save()

            return task

        except Task.DoesNotExist:
            raise ObjectDoesNotExist(f"Task with id {task_id} does not exist.")
        except Exception as e:
            raise Exception(f"Error restoring task: {str(e)}")
        
    def delete_task(self, task_id):
        try:
            task = self._get_task_base_on_task_id(task_id)
            
            task.entity.soft_delete()

            return task

        except Task.DoesNotExist:
            raise ObjectDoesNotExist(f"Task with id {task_id} does not exist.")
        except Exception as e:
            raise Exception(f"Error deleting task: {str(e)}")
        
    def _get_task_base_on_task_id(self, task_id):
        try:
            task = Task.objects.select_related('entity').get(entity_id=task_id, entity__deleted_at__isnull=True)
            return task
        except Task.DoesNotExist:
            raise ObjectDoesNotExist(f"Task with id {task_id} does not exist or is deleted.")
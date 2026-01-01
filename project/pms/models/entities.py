import uuid
from django.db import models
from django.utils import timezone
from django.db.models import UniqueConstraint

from pms.models.PmsUser import PmsUser

class Entity(models.Model):
    ENTITY_TYPE_CHOICES = [
        ('project', 'Project'),
        ('phase', 'Phase'),
        ('task', 'Task'),
    ]

    entity_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entity_type = models.CharField(max_length=20, choices=ENTITY_TYPE_CHOICES)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(PmsUser, on_delete=models.SET_NULL, null=True)

    is_active = models.BooleanField(default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_deleted(self):
        return self.deleted_at is not None

    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save()

    def __str__(self):
        return f"{self.name} ({self.entity_type})"
    

    class Meta:
            db_table = "pms_entity"
            
            constraints = [
                models.UniqueConstraint(
                    fields=['owner', 'name', 'entity_type', 'deleted_at'], 
                    name='unique_active_entity_per_owner'
                )
            ]
            
            indexes = [
                models.Index(fields=['entity_type'])
            ]


class Project(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('archived', 'Archived'),
        ('completed', 'Completed'),
    ]

    entity = models.OneToOneField(Entity, on_delete=models.CASCADE, primary_key=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    estimate_time = models.PositiveIntegerField(help_text="Estimated time in hours")

    def __str__(self):
        return self.entity.name

    class Meta:
            db_table = "pms_project"
            indexes = [
                models.Index(fields=['entity']),
                models.Index(fields=['start_date', 'end_date']),
            ]

class Phase(models.Model):
    STATUS_CHOICES = [
        ('planned', 'Planned'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('delayed', 'Delayed'),
        ('archived', 'Archived'),
    ]

    entity = models.OneToOneField(Entity, on_delete=models.CASCADE, primary_key=True)
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    estimate_time = models.PositiveIntegerField(help_text="Estimated time in hours")

    def __str__(self):
        return f"{self.entity.name} (Phase of {self.project})"
    
    class Meta:
        db_table = "pms_phase"
        indexes = [
            models.Index(fields=['entity']),
            models.Index(fields=['project']),
            models.Index(fields=['start_date', 'end_date']),
        ]


class Task(models.Model):
    STATUS_CHOICES = [
        ('init', 'Init'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
        ('blocked', 'Blocked'),
        ('verified', 'Verified'),
        ('archived', 'Archived'),
    ]

    entity = models.OneToOneField(Entity, on_delete=models.CASCADE, primary_key=True)
    phase = models.ForeignKey(Phase, on_delete=models.CASCADE)
    
    priority = models.IntegerField(
        default=2,
        help_text="Numeric priority level, used for color coded UI (1=High, 2=Medium, 3=Low...etc)"
    )
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='init')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    estimate_time = models.PositiveIntegerField(help_text="Estimated time in hours", null=True, blank=True)

    def __str__(self):
        return self.entity.name
    
    class Meta:
        db_table = "pms_task"
        indexes = [
            models.Index(fields=['entity']),
            models.Index(fields=['phase']),
            models.Index(fields=['start_date', 'end_date']),
            models.Index(fields=['priority']),
        ]


class TaskDependency(models.Model):
    task_dependency_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    prior_task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='prior_dependencies')
    latter_task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='latter_dependencies')

    def __str__(self):
        return f"{self.prior_task} -> {self.latter_task}"

    class Meta:
        unique_together = ('prior_task', 'latter_task')
        db_table = "pms_task_dependency"
        indexes = [
            models.Index(fields=['prior_task']), 
            models.Index(fields=['latter_task']),
        ]
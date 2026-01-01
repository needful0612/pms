from django.urls import path
from .views.home import HomeView
from .views.ProjectsList import ProjectsListView

urlpatterns = [
    path("home/", HomeView.as_view(), name="pms.home"),
    path("projects/list", ProjectsListView.as_view(), name="pms.projects.list"),
]
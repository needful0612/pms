from django.views.generic import TemplateView

class HomeView(TemplateView):
    template_name = "pms/pages/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        return context

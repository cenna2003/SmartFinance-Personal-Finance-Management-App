from django.contrib.auth.models import AnonymousUser
from .models import Profile
from .services.dashboard_service import DashboardService

def dashboard_context(request):
    context = {}
    if not isinstance(request.user, AnonymousUser) and request.user.is_authenticated:
        profile, _ = Profile.objects.get_or_create(user=request.user)
        service = DashboardService(request.user)
        context.update({
            'dashboard_stats': service.get_stats(),
            'recent_transactions': service.get_recent_transactions(),
            'currency': profile.currency_preference,
        })
    return context


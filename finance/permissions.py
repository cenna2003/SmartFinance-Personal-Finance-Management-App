from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied

class UserRequiredMixin(LoginRequiredMixin):
    """Ensure user is authenticated and owns the object"""
    
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if obj.user != self.request.user:
            raise PermissionDenied("You can only edit your own data.")
        return obj


from django.db.models import Q
from ..models import Income

class IncomeService:
    def __init__(self, user):
        self.user = user
    
    def get_incomes(self, **filters):
        queryset = Income.objects.filter(user=self.user)
        
        if 'category' in filters:
            queryset = queryset.filter(category=filters['category'])
        if 'date_from' in filters:
            queryset = queryset.filter(date__gte=filters['date_from'])
        if 'date_to' in filters:
            queryset = queryset.filter(date__lte=filters['date_to'])
        if 'search' in filters:
            queryset = queryset.filter(
                Q(title__icontains=filters['search']) |
                Q(source__icontains=filters['search'])
            )
        
        return queryset
    
    def get_stats(self):
        return {
            'total': self.user.incomes.count(),
            'this_month': self.user.incomes.filter(date__month='now'.month).count(),
        }


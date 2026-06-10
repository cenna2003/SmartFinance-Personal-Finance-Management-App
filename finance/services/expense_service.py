from django.db.models import Q
from ..models import Expense

class ExpenseService:
    def __init__(self, user):
        self.user = user
    
    def get_expenses(self, **filters):
        queryset = Expense.objects.filter(user=self.user)
        
        if 'category' in filters:
            queryset = queryset.filter(category=filters['category'])
        if 'date_from' in filters:
            queryset = queryset.filter(date__gte=filters['date_from'])
        if 'date_to' in filters:
            queryset = queryset.filter(date__lte=filters['date_to'])
        if 'search' in filters:
            queryset = queryset.filter(
                Q(title__icontains=filters['search']) |
                Q(description__icontains=filters['search'])
            )
        
        return queryset
    
    def create_expense(self, **data):
        expense = Expense.objects.create(user=self.user, **data)
        return expense
    
    def get_stats(self):
        return {
            'total': self.user.expenses.count(),
            'this_month': self.user.expenses.filter(date__month='now'.month).count(),
        }


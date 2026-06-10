from django.utils import timezone
from ..models import Budget, Expense

class BudgetService:
    def __init__(self, user):
        self.user = user
    
    def get_current_month_budget(self):
        today = timezone.now().date()
        return self.user.budgets.filter(
            month=today.month, year=today.year
        ).first()
    
    def get_utilization(self, budget):
        expenses = self.user.expenses.filter(
            date__month=budget.month,
            date__year=budget.year
        )
        if budget.category:
            expenses = expenses.filter(category=budget.category)
        
        spent = expenses.aggregate(total=models.Sum('amount'))['total'] or 0
        return (spent / budget.amount * 100) if budget.amount > 0 else 0
    
    def get_alerts(self):
        alerts = []
        current_budget = self.get_current_month_budget()
        if current_budget and self.get_utilization(current_budget) > current_budget.alert_threshold:
            alerts.append(f'Budget alert: {current_budget.category or "Overall"} budget is {self.get_utilization(current_budget):.1f}% utilized')
        return alerts


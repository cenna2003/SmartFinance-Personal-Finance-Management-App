import calendar

from django.db.models import Sum
from django.utils import timezone

from ..models import Expense, Income, Budget

class DashboardService:
    def __init__(self, user):
        self.user = user

    def _get_budget_snapshot(self, today, current_month_expenses):
        monthly_budgets = self.user.budgets.filter(month=today.month, year=today.year)
        overall_budget = monthly_budgets.filter(category__isnull=True).first()

        if overall_budget:
            budget_total = overall_budget.amount
        else:
            budget_total = monthly_budgets.aggregate(total=Sum('amount'))['total'] or 0

        if not budget_total:
            return {
                'budget_total': 0,
                'budget_remaining': 0,
                'budget_over_amount': 0,
                'budget_utilization': 0,
                'budget_utilization_progress': 0,
                'has_budget': False,
            }

        budget_remaining = budget_total - current_month_expenses
        budget_over_amount = abs(budget_remaining) if budget_remaining < 0 else 0
        budget_utilization = (current_month_expenses / budget_total) * 100 if budget_total > 0 else 0

        return {
            'budget_total': round(budget_total, 2),
            'budget_remaining': round(budget_remaining, 2),
            'budget_over_amount': round(budget_over_amount, 2),
            'budget_utilization': round(budget_utilization, 2),
            'budget_utilization_progress': round(min(budget_utilization, 100), 2),
            'has_budget': True,
        }
    
    def get_stats(self):
        today = timezone.now().date()
        month_start = today.replace(day=1)
        month_end = today.replace(day=calendar.monthrange(today.year, today.month)[1])
        
        total_income = self.user.incomes.aggregate(Sum('amount'))['amount__sum'] or 0
        total_expenses = self.user.expenses.aggregate(Sum('amount'))['amount__sum'] or 0
        net_savings = total_income - total_expenses
        
        current_month_income = self.user.incomes.filter(date__gte=month_start, date__lte=month_end).aggregate(Sum('amount'))['amount__sum'] or 0
        current_month_expenses = self.user.expenses.filter(date__gte=month_start, date__lte=month_end).aggregate(Sum('amount'))['amount__sum'] or 0
        current_month_net = current_month_income - current_month_expenses
        budget_snapshot = self._get_budget_snapshot(today, current_month_expenses)
        
        return {
            'total_income': round(total_income, 2),
            'total_expenses': round(total_expenses, 2),
            'net_savings': round(net_savings, 2),
            'current_month_income': round(current_month_income, 2),
            'current_month_expenses': round(current_month_expenses, 2),
            'current_month_net': round(current_month_net, 2),
            **budget_snapshot,
        }
    
    def get_recent_transactions(self):
        expenses = self.user.expenses.order_by('-date')[:5]
        incomes = self.user.incomes.order_by('-date')[:5]
        transactions = list(expenses) + list(incomes)
        transactions.sort(
            key=lambda txn: (txn.date, getattr(txn, 'created_at', None)),
            reverse=True,
        )
        return transactions[:5]
    
    def get_chart_data(self):
        today = timezone.now().date()
        month_start = today.replace(day=1)
        days_in_month = calendar.monthrange(today.year, today.month)[1]
        month_end = today.replace(day=days_in_month)

        month_expenses = self.user.expenses.filter(date__gte=month_start, date__lte=month_end)
        month_incomes = self.user.incomes.filter(date__gte=month_start, date__lte=month_end)

        expense_totals_by_day = {
            item['date'].day: float(item['total'])
            for item in month_expenses.values('date').annotate(total=Sum('amount'))
        }
        income_totals_by_day = {
            item['date'].day: float(item['total'])
            for item in month_incomes.values('date').annotate(total=Sum('amount'))
        }

        day_labels = [str(day) for day in range(1, days_in_month + 1)]
        income_series = [income_totals_by_day.get(day, 0) for day in range(1, days_in_month + 1)]
        expense_series = [expense_totals_by_day.get(day, 0) for day in range(1, days_in_month + 1)]

        category_expenses = month_expenses.values('category__name').annotate(total=Sum('amount')).order_by('-total')
        expense_labels = [item['category__name'] or 'Uncategorized' for item in category_expenses[:6]]
        expense_data = [float(item['total']) for item in category_expenses[:6]]

        return {
            'income_expense_chart': {
                'labels': day_labels,
                'income': income_series,
                'expenses': expense_series,
                'month_name': today.strftime('%B %Y'),
            },
            'expense_chart': {
                'labels': expense_labels,
                'data': expense_data,
            },
        }


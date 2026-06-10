from decimal import Decimal
from django.db.models import Sum
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from ..models import Expense, Budget

ZERO = Decimal('0')
EXPENSE_INCREASE_THRESHOLD = Decimal('1.10')
BUDGET_ALERT_THRESHOLD = Decimal('0.90')
SAVINGS_THRESHOLD = Decimal('0.10')


class InsightService:
    def __init__(self, user):
        self.user = user
    
    def get_insights(self):
        insights = []
        today = timezone.now().date()
        last_month = today - relativedelta(months=1)
        
        # Current month expenses
        current_expenses = self.user.expenses.filter(date__month=today.month, date__year=today.year).aggregate(total=Sum('amount'))['total'] or ZERO
        last_month_expenses = self.user.expenses.filter(
            date__month=last_month.month, 
            date__year=last_month.year
        ).aggregate(total=Sum('amount'))['total'] or ZERO
        
        if last_month_expenses > ZERO and current_expenses > last_month_expenses * EXPENSE_INCREASE_THRESHOLD:
            change_pct = ((current_expenses / last_month_expenses) - 1) * 100
            insights.append(f"Your expenses increased by {change_pct:.0f}% compared to last month.")
        elif current_expenses > ZERO and last_month_expenses == ZERO:
            insights.append("You started recording expenses this month. Keep tracking to spot trends over time.")
        
        # Budget check
        current_budget = self.user.budgets.filter(month=today.month, year=today.year).first()
        if current_budget and current_expenses > current_budget.amount * BUDGET_ALERT_THRESHOLD:
            insights.append("You're close to exceeding your monthly budget.")
        
        # Category analysis
        top_category = self.user.expenses.filter(
            date__gte=(today - relativedelta(months=1))
        ).values('category__name').annotate(total=Sum('amount')).order_by('-total').first()
        if top_category:
            category_name = top_category['category__name'] or 'Uncategorized'
            insights.append(f"Your biggest expense category is {category_name} ({top_category['total']:.2f}).")
        
        # Savings improvement
        incomes = self.user.incomes.filter(date__gte=(today - relativedelta(months=1))).aggregate(total=Sum('amount'))['total'] or ZERO
        if incomes > current_expenses * SAVINGS_THRESHOLD:
            insights.append("Good job! You're saving more than 10% of your income.")
        
        return insights[:3]  # Top 3 insights


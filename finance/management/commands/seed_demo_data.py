from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from faker import Faker
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from decimal import Decimal
import random
from finance.models import (
    Profile, ExpenseCategory, IncomeCategory, 
    Expense, Income, Budget
)

fake = Faker()

class Command(BaseCommand):
    help = 'Seed demo data for SmartFinance'

    def handle(self, *args, **options):
        self.stdout.write('Seeding demo data...')
        
        # Create demo categories
        categories_data = {
            'expense': [
                {'name': 'Food & Dining', 'icon': 'fa-utensils'},
                {'name': 'Transportation', 'icon': 'fa-car'},
                {'name': 'Entertainment', 'icon': 'fa-film'},
                {'name': 'Bills & Utilities', 'icon': 'fa-lightbulb'},
                {'name': 'Shopping', 'icon': 'fa-shopping-bag'},
                {'name': 'Healthcare', 'icon': 'fa-heart'},
            ],
            'income': [
                {'name': 'Salary', 'icon': 'fa-briefcase'},
                {'name': 'Freelance', 'icon': 'fa-laptop'},
                {'name': 'Investments', 'icon': 'fa-chart-line'},
            ]
        }
        
        for cat_type, data in categories_data.items():
            for item in data:
                model = ExpenseCategory if cat_type == 'expense' else IncomeCategory
                model.objects.get_or_create(name=item['name'], defaults={'icon': item['icon']})
        
        # Create demo user
        if not User.objects.filter(username='demo').exists():
            user = User.objects.create_user(
                username='demo',
                email=fake.email(),
                password='demo123'
            )
            Profile.objects.create(
                user=user,
                phone=fake.phone_number()[:15],
                currency_preference='₹',
                monthly_saving_goal=Decimal('500.00')
            )
            self.stdout.write(self.style.SUCCESS(f'Created demo user: demo/demo123'))
        else:
            user = User.objects.get(username='demo')
        
        # Generate transactions
        today = date.today()
        for i in range(25):
            expense_date = today - timedelta(days=random.randint(1, 90))
            
            # Random expense
            Expense.objects.create(
                user=user,
                title=fake.catch_phrase(),
                amount=Decimal(str(random.uniform(5, 150))),
                category=ExpenseCategory.objects.order_by('?').first(),
                date=expense_date,
                payment_method=random.choice(['card', 'cash', 'bank']),
                description=fake.sentence(nb_words=6),
                is_recurring=random.choice([True, False]),
            )
            
            # Random income (less frequent)
            if i % 3 == 0:
                Income.objects.create(
                    user=user,
                    title=fake.job(),
                    amount=Decimal(str(random.uniform(200, 3000))),
                    category=IncomeCategory.objects.order_by('?').first(),
                    date=expense_date.replace(day=1),
                    source=fake.company(),
                )
        
        # Create budgets
        for month_back in range(3):
            month_date = today - relativedelta(months=month_back)
            Budget.objects.get_or_create(
                user=user,
                month=month_date.month,
                year=month_date.year,
                category=None,  # Overall budget
                defaults={
                    'amount': Decimal('2000.00'),
                    'alert_threshold': 85
                }
            )
            
            # Category budget
            cat = ExpenseCategory.objects.order_by('?').first()
            Budget.objects.get_or_create(
                user=user,
                month=month_date.month,
                year=month_date.year,
                category=cat,
                defaults={'amount': Decimal('400.00')}
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully seeded demo data for user "demo"!\n'
                f'Login: demo / demo123\n'
                f'Runserver and visit /admin/ or /dashboard/'
            )
        )


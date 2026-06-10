from datetime import date
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Budget, Expense, ExpenseCategory, Income, IncomeCategory
from .services.dashboard_service import DashboardService
from .services.insight_service import InsightService
from .templatetags.finance_ui import category_theme


class InsightServiceTests(TestCase):
    def test_get_insights_handles_decimal_thresholds_without_type_error(self):
        user = get_user_model().objects.create_user(
            username='insight-user',
            password='test-pass-123',
        )
        category = ExpenseCategory.objects.create(name='Food')
        today = timezone.now().date()
        last_month = today - relativedelta(months=1)

        Expense.objects.create(
            user=user,
            title='Groceries',
            amount=Decimal('120.00'),
            category=category,
            date=today,
        )
        Expense.objects.create(
            user=user,
            title='Dining',
            amount=Decimal('100.00'),
            category=category,
            date=last_month,
        )
        Budget.objects.create(
            user=user,
            month=today.month,
            year=today.year,
            amount=Decimal('130.00'),
        )

        insights = InsightService(user).get_insights()

        self.assertIn('Your expenses increased by 20% compared to last month.', insights)
        self.assertIn("You're close to exceeding your monthly budget.", insights)
        self.assertIn('Your biggest expense category is Food (220.00).', insights)


class LandingViewTests(TestCase):
    def test_landing_page_is_accessible_for_authenticated_users(self):
        user = get_user_model().objects.create_user(
            username='landing-user',
            password='test-pass-123',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('finance:landing'), HTTP_HOST='127.0.0.1')

        self.assertEqual(response.status_code, 200)

    def test_landing_page_does_not_render_dashboard_sidebar(self):
        user = get_user_model().objects.create_user(
            username='landing-layout-user',
            password='test-pass-123',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('finance:landing'), HTTP_HOST='127.0.0.1')

        self.assertContains(response, 'Features')
        self.assertNotContains(response, 'Quick Actions')
        self.assertNotContains(response, 'Transactions')


class PublicAuthTemplateTests(TestCase):
    def test_login_page_uses_public_layout(self):
        response = self.client.get(reverse('finance:login'), HTTP_HOST='127.0.0.1')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Login')
        self.assertContains(response, 'class="form-control')
        self.assertNotContains(response, 'Quick Actions')
        self.assertNotContains(response, 'Dashboard')

    def test_signup_page_uses_public_layout(self):
        response = self.client.get(reverse('finance:signup'), HTTP_HOST='127.0.0.1')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sign Up')
        self.assertContains(response, 'class="form-control')
        self.assertNotContains(response, 'Quick Actions')
        self.assertNotContains(response, 'Dashboard')


class LogoutFlowTests(TestCase):
    def test_logout_get_redirects_to_landing_page(self):
        user = get_user_model().objects.create_user(
            username='logout-user',
            password='test-pass-123',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('finance:logout'), HTTP_HOST='127.0.0.1')

        self.assertRedirects(response, reverse('finance:landing'), fetch_redirect_response=False)

    def test_logout_post_redirects_to_landing_page(self):
        user = get_user_model().objects.create_user(
            username='logout-post-user',
            password='test-pass-123',
        )
        self.client.force_login(user)

        response = self.client.post(reverse('finance:logout'), HTTP_HOST='127.0.0.1')

        self.assertRedirects(response, reverse('finance:landing'), fetch_redirect_response=False)


class PasswordResetFlowTests(TestCase):
    def test_password_reset_post_sends_email_and_redirects(self):
        get_user_model().objects.create_user(
            username='reset-user',
            email='reset@example.com',
            password='test-pass-123',
        )

        response = self.client.post(
            reverse('finance:password_reset'),
            {'email': 'reset@example.com'},
            HTTP_HOST='127.0.0.1',
        )

        self.assertRedirects(response, reverse('finance:password_reset_done'), fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/reset/', mail.outbox[0].body)


class CategoryThemeTests(TestCase):
    def test_income_categories_default_to_income_theme(self):
        category = IncomeCategory.objects.create(name='Bonus', icon='bi-bi-cash')

        self.assertEqual(category_theme(category), 'income')


class DashboardServiceTests(TestCase):
    def test_chart_data_includes_current_month_income_and_expense_series(self):
        user = get_user_model().objects.create_user(
            username='dashboard-user',
            password='test-pass-123',
        )
        expense_category = ExpenseCategory.objects.create(name='Food')
        income_category = IncomeCategory.objects.create(name='Salary')
        today = timezone.now().date()

        Expense.objects.create(
            user=user,
            title='Groceries',
            amount=Decimal('850.00'),
            category=expense_category,
            date=today.replace(day=2),
        )
        Expense.objects.create(
            user=user,
            title='Dining',
            amount=Decimal('1200.00'),
            category=expense_category,
            date=today.replace(day=5),
        )
        Income.objects.create(
            user=user,
            title='Salary',
            amount=Decimal('45000.00'),
            category=income_category,
            date=today.replace(day=1),
        )

        chart_data = DashboardService(user).get_chart_data()

        self.assertEqual(chart_data['income_expense_chart']['month_name'], today.strftime('%B %Y'))
        self.assertEqual(chart_data['income_expense_chart']['income'][0], 45000.0)
        self.assertEqual(chart_data['income_expense_chart']['expenses'][1], 850.0)
        self.assertIn('Food', chart_data['expense_chart']['labels'])

    def test_budget_stats_aggregate_monthly_category_budgets(self):
        user = get_user_model().objects.create_user(
            username='budget-user',
            password='test-pass-123',
        )
        food = ExpenseCategory.objects.create(name='Food')
        travel = ExpenseCategory.objects.create(name='Travel')
        today = timezone.now().date()

        Budget.objects.create(user=user, month=today.month, year=today.year, category=food, amount=Decimal('5000.00'))
        Budget.objects.create(user=user, month=today.month, year=today.year, category=travel, amount=Decimal('4000.00'))

        Expense.objects.create(
            user=user,
            title='Groceries',
            amount=Decimal('3000.00'),
            category=food,
            date=today,
        )
        Expense.objects.create(
            user=user,
            title='Taxi',
            amount=Decimal('4500.00'),
            category=travel,
            date=today,
        )

        stats = DashboardService(user).get_stats()

        self.assertEqual(stats['budget_total'], Decimal('9000.00'))
        self.assertEqual(stats['budget_remaining'], Decimal('1500.00'))
        self.assertEqual(stats['budget_utilization'], Decimal('83.33'))
        self.assertEqual(stats['budget_utilization_progress'], Decimal('83.33'))


class ReportViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='report-user',
            password='test-pass-123',
        )
        self.expense_category = ExpenseCategory.objects.create(name='Food')
        self.income_category = IncomeCategory.objects.create(name='Salary')
        self.client.force_login(self.user)

    def test_reports_page_filters_totals_by_selected_period(self):
        Expense.objects.create(
            user=self.user,
            title='Groceries',
            amount=Decimal('500.00'),
            category=self.expense_category,
            date=date(2026, 3, 10),
        )
        Expense.objects.create(
            user=self.user,
            title='Old expense',
            amount=Decimal('200.00'),
            category=self.expense_category,
            date=date(2026, 2, 28),
        )
        Income.objects.create(
            user=self.user,
            title='Salary',
            amount=Decimal('3000.00'),
            category=self.income_category,
            date=date(2026, 3, 12),
        )
        Income.objects.create(
            user=self.user,
            title='Old income',
            amount=Decimal('1500.00'),
            category=self.income_category,
            date=date(2026, 2, 15),
        )

        response = self.client.get(
            reverse('finance:reports'),
            {'start_date': '2026-03-01', 'end_date': '2026-03-31'},
            HTTP_HOST='127.0.0.1',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['report_stats']['total_income'], Decimal('3000.00'))
        self.assertEqual(response.context['report_stats']['total_expenses'], Decimal('500.00'))
        self.assertEqual(response.context['report_stats']['net_savings'], Decimal('2500.00'))
        self.assertEqual(response.context['transaction_count'], 2)
        self.assertContains(response, 'Selected period:')
        self.assertContains(response, '2026-03-01')
        self.assertContains(response, '2026-03-31')

    def test_export_csv_uses_selected_period(self):
        Expense.objects.create(
            user=self.user,
            title='March expense',
            amount=Decimal('800.00'),
            category=self.expense_category,
            date=date(2026, 3, 8),
        )
        Expense.objects.create(
            user=self.user,
            title='February expense',
            amount=Decimal('350.00'),
            category=self.expense_category,
            date=date(2026, 2, 8),
        )

        response = self.client.get(
            reverse('finance:export_csv'),
            {'start_date': '2026-03-01', 'end_date': '2026-03-31'},
            HTTP_HOST='127.0.0.1',
        )

        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')
        self.assertIn('March expense', content)
        self.assertNotIn('February expense', content)

    def test_export_pdf_returns_styled_pdf_for_selected_period(self):
        Expense.objects.create(
            user=self.user,
            title='Laptop repair',
            amount=Decimal('1800.00'),
            category=self.expense_category,
            date=date(2026, 3, 9),
        )
        Income.objects.create(
            user=self.user,
            title='Freelance project',
            amount=Decimal('6500.00'),
            category=self.income_category,
            date=date(2026, 3, 11),
            source='Client transfer',
        )

        response = self.client.get(
            reverse('finance:export_pdf'),
            {'start_date': '2026-03-01', 'end_date': '2026-03-31'},
            HTTP_HOST='127.0.0.1',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment; filename="smartfinance_report.pdf"', response['Content-Disposition'])
        self.assertGreater(len(response.content), 1500)


class SearchViewTests(TestCase):
    def test_dashboard_search_returns_matching_results(self):
        user = get_user_model().objects.create_user(
            username='search-user',
            password='test-pass-123',
        )
        expense_category = ExpenseCategory.objects.create(name='Food')
        income_category = IncomeCategory.objects.create(name='Salary')
        today = timezone.now().date()

        Expense.objects.create(
            user=user,
            title='Groceries',
            amount=Decimal('950.00'),
            category=expense_category,
            date=today,
            description='Weekly food shopping',
        )
        Income.objects.create(
            user=user,
            title='Salary payout',
            amount=Decimal('45000.00'),
            category=income_category,
            date=today,
            source='Company payroll',
        )

        self.client.force_login(user)
        response = self.client.get(reverse('finance:search'), {'q': 'salary'}, HTTP_HOST='127.0.0.1')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Salary payout')
        self.assertContains(response, 'Export PDF')

    def test_generic_transactions_search_shows_transaction_results(self):
        user = get_user_model().objects.create_user(
            username='search-transactions-user',
            password='test-pass-123',
        )
        expense_category = ExpenseCategory.objects.create(name='Food')
        income_category = IncomeCategory.objects.create(name='Bonus')
        today = timezone.now().date()

        Expense.objects.create(
            user=user,
            title='Lunch',
            amount=Decimal('250.00'),
            category=expense_category,
            date=today,
        )
        Income.objects.create(
            user=user,
            title='Freelance payment',
            amount=Decimal('1500.00'),
            category=income_category,
            date=today,
        )

        self.client.force_login(user)
        response = self.client.get(reverse('finance:search'), {'q': 'transactions'}, HTTP_HOST='127.0.0.1')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Lunch')
        self.assertContains(response, 'Freelance payment')
        self.assertNotContains(response, 'No matches found')

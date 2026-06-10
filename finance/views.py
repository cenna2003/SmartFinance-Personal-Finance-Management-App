from django.shortcuts import redirect, render
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView, View
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordResetView
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib import messages
from django.urls import reverse_lazy
from django.db.models import Q, Sum
from django.http import JsonResponse
from urllib.parse import urlencode
from crispy_forms.helper import FormHelper
from .models import Expense, Income, Budget, Profile, ExpenseCategory, IncomeCategory
from .forms import SignUpForm, ExpenseForm, IncomeForm, BudgetForm, ProfileForm
from .permissions import UserRequiredMixin
from .services import dashboard_service, expense_service, income_service, budget_service, report_service, insight_service

class LandingView(TemplateView):
    template_name = 'landing.html'

class SignUpView(SuccessMessageMixin, CreateView):
    model = get_user_model()
    form_class = SignUpForm
    template_name = 'registration/signup.html'
    success_url = reverse_lazy('finance:dashboard')
    success_message = 'Account created successfully.'

    def form_valid(self, form):
        response = super().form_valid(form)
        Profile.objects.get_or_create(user=self.object)
        login(self.request, self.object)
        return response


class LogoutRedirectView(View):
    def get(self, request, *args, **kwargs):
        logout(request)
        return redirect('finance:landing')

    def post(self, request, *args, **kwargs):
        logout(request)
        return redirect('finance:landing')

class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        service = dashboard_service.DashboardService(self.request.user)
        context['dashboard_stats'] = service.get_stats()
        context['recent_transactions'] = service.get_recent_transactions()
        context['chart_data'] = service.get_chart_data()
        context['currency'] = profile.currency_preference
        context['insights'] = insight_service.InsightService(self.request.user).get_insights()
        return context


class SearchView(LoginRequiredMixin, TemplateView):
    template_name = 'search_results.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = (self.request.GET.get('q') or '').strip()
        query_lower = query.lower()

        expense_results = Expense.objects.none()
        income_results = Income.objects.none()
        budget_results = Budget.objects.none()
        show_report_links = bool(query)

        transaction_keywords = {'transaction', 'transactions', 'activity', 'activities'}
        expense_keywords = {'expense', 'expenses', 'spending'}
        income_keywords = {'income', 'incomes', 'earning', 'earnings', 'salary'}
        budget_keywords = {'budget', 'budgets'}
        report_keywords = {'report', 'reports', 'export', 'exports'}

        if query:
            expense_queryset = Expense.objects.filter(user=self.request.user).filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(category__name__icontains=query)
            ).select_related('category')

            income_queryset = Income.objects.filter(user=self.request.user).filter(
                Q(title__icontains=query) |
                Q(source__icontains=query) |
                Q(description__icontains=query) |
                Q(category__name__icontains=query)
            ).select_related('category')

            budget_queryset = Budget.objects.filter(user=self.request.user).filter(
                Q(category__name__icontains=query)
            ).select_related('category')

            if query_lower in transaction_keywords:
                expense_results = Expense.objects.filter(user=self.request.user).select_related('category')[:8]
                income_results = Income.objects.filter(user=self.request.user).select_related('category')[:8]
            else:
                expense_results = expense_queryset[:8]
                income_results = income_queryset[:8]

            if query_lower in expense_keywords and not expense_results:
                expense_results = Expense.objects.filter(user=self.request.user).select_related('category')[:8]

            if query_lower in income_keywords and not income_results:
                income_results = Income.objects.filter(user=self.request.user).select_related('category')[:8]

            if query_lower in budget_keywords:
                budget_results = Budget.objects.filter(user=self.request.user).select_related('category')[:8]
            else:
                budget_results = budget_queryset[:8]

            show_report_links = True

        report_links = [
            {'label': 'Open reports', 'url': reverse_lazy('finance:reports')},
            {'label': 'Export CSV', 'url': reverse_lazy('finance:export_csv')},
            {'label': 'Export PDF', 'url': reverse_lazy('finance:export_pdf')},
        ]

        context.update({
            'query': query,
            'expense_results': expense_results,
            'income_results': income_results,
            'budget_results': budget_results,
            'report_links': report_links,
            'show_report_links': show_report_links,
            'has_results': any([
                expense_results.exists() if query else False,
                income_results.exists() if query else False,
                budget_results.exists() if query else False,
                show_report_links,
            ]),
        })
        return context

class ProfileView(LoginRequiredMixin, DetailView):
    model = Profile
    template_name = 'profile.html'
    context_object_name = 'profile'
    
    def get_object(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile

class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Profile
    form_class = ProfileForm
    template_name = 'profile_form.html'
    success_message = 'Profile updated successfully!'
    
    def get_object(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile
    
    def get_success_url(self):
        return reverse_lazy('finance:profile')

class ExpenseListView(LoginRequiredMixin, ListView):
    model = Expense
    template_name = 'expenses/list.html'
    context_object_name = 'expenses'
    paginate_by = 10
    
    def get_queryset(self):
        queryset = Expense.objects.filter(user=self.request.user)
        search = self.request.GET.get('search')
        category = self.request.GET.get('category')
        date_from = self.request.GET.get('date_from')

        if search:
            queryset = queryset.filter(Q(title__icontains=search) | Q(description__icontains=search))
        if category:
            queryset = queryset.filter(category_id=category)
        if date_from:
            queryset = queryset.filter(date__gte=date_from)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = ExpenseCategory.objects.order_by('name')
        return context

class ExpenseDetailView(UserRequiredMixin, DetailView):
    model = Expense
    template_name = 'expenses/detail.html'

class ExpenseCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Expense
    form_class = ExpenseForm
    template_name = 'expenses/form.html'
    success_message = 'Expense added successfully!'
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('finance:expense_list')

class ExpenseUpdateView(UserRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Expense
    form_class = ExpenseForm
    template_name = 'expenses/form.html'
    success_message = 'Expense updated successfully!'
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def get_success_url(self):
        return reverse_lazy('finance:expense_list')

class ExpenseDeleteView(UserRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Expense
    template_name = 'expenses/delete_confirm.html'
    success_message = 'Expense deleted successfully!'
    success_url = reverse_lazy('finance:expense_list')

class IncomeListView(LoginRequiredMixin, ListView):
    model = Income
    template_name = 'income/list.html'
    context_object_name = 'incomes'
    paginate_by = 10
    
    def get_queryset(self):
        return Income.objects.filter(user=self.request.user)

class IncomeCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Income
    form_class = IncomeForm
    template_name = 'income/form.html'
    success_message = 'Income added successfully!'
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('finance:income_list')

class IncomeUpdateView(UserRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Income
    form_class = IncomeForm
    template_name = 'income/form.html'
    success_message = 'Income updated successfully!'
    
    def get_success_url(self):
        return reverse_lazy('finance:income_list')

class IncomeDeleteView(UserRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Income
    template_name = 'income/delete_confirm.html'
    success_message = 'Income deleted successfully!'
    success_url = reverse_lazy('finance:income_list')

class BudgetListView(LoginRequiredMixin, ListView):
    model = Budget
    template_name = 'budgets/list.html'
    context_object_name = 'budgets'
    
    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        budget_cards = []

        for budget in context['budgets']:
            expenses = self.request.user.expenses.filter(
                date__month=budget.month,
                date__year=budget.year,
            )
            if budget.category:
                expenses = expenses.filter(category=budget.category)

            spent = expenses.aggregate(total=Sum('amount'))['total'] or 0
            utilization = float(budget.utilization)
            progress_width = min(utilization, 100)

            if utilization >= 100:
                status = 'danger'
            elif utilization >= budget.alert_threshold:
                status = 'warning'
            else:
                status = 'success'

            budget_cards.append({
                'budget': budget,
                'spent': spent,
                'progress_width': progress_width,
                'status': status,
                'over_budget_amount': max(spent - budget.amount, 0),
                'remaining_amount': max(budget.amount - spent, 0),
            })

        context['budget_cards'] = budget_cards
        return context

class BudgetCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Budget
    form_class = BudgetForm
    template_name = 'budgets/form.html'
    success_message = 'Budget created successfully!'
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('finance:budget_list')

class BudgetUpdateView(UserRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Budget
    form_class = BudgetForm
    template_name = 'budgets/form.html'
    success_message = 'Budget updated successfully!'
    
    def get_success_url(self):
        return reverse_lazy('finance:budget_list')

class BudgetDeleteView(UserRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Budget
    template_name = 'budgets/delete_confirm.html'
    success_message = 'Budget deleted successfully!'
    success_url = reverse_lazy('finance:budget_list')

class ReportView(LoginRequiredMixin, TemplateView):
    template_name = 'reports/report.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        service = report_service.ReportService(self.request.user)
        report_data = service.get_report_data(start_date=start_date, end_date=end_date)

        export_params = {}
        if report_data['start_date_value']:
            export_params['start_date'] = report_data['start_date_value']
        if report_data['end_date_value']:
            export_params['end_date'] = report_data['end_date_value']

        context.update(report_data)
        context['currency'] = profile.currency_preference
        context['export_query'] = f"?{urlencode(export_params)}" if export_params else ''
        return context

class ExportCSVView(LoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        service = report_service.ReportService(request.user)
        response = service.export_csv(
            start_date=request.GET.get('start_date'),
            end_date=request.GET.get('end_date'),
        )
        return response

class ExportPDFView(LoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        service = report_service.ReportService(request.user)
        response = service.export_pdf(
            start_date=request.GET.get('start_date'),
            end_date=request.GET.get('end_date'),
        )
        return response


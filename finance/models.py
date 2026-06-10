from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.urls import reverse
from decimal import Decimal
from dateutil.relativedelta import relativedelta

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=15, blank=True)
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True)
    currency_preference = models.CharField(max_length=3, default='₹')
    monthly_saving_goal = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    
    def __str__(self):
        return self.user.username

class ExpenseCategory(models.Model):
    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, blank=True)  # e.g., 'fa-utensils'
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = 'Expense Categories'
    
    def __str__(self):
        return self.name

class IncomeCategory(models.Model):
    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = 'Income Categories'
    
    def __str__(self):
        return self.name

class Expense(models.Model):
    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('card', 'Credit/Debit Card'),
        ('bank', 'Bank Transfer'),
        ('online', 'Online Payment'),
    ]
    
    RECURRING_TYPES = [
        ('none', 'One-time'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expenses')
    title = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    category = models.ForeignKey(ExpenseCategory, on_delete=models.SET_NULL, null=True, related_name='expenses')
    date = models.DateField()
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash')
    description = models.TextField(blank=True)
    receipt_image = models.ImageField(upload_to='receipts/', blank=True, null=True)
    is_recurring = models.BooleanField(default=False)
    recurring_type = models.CharField(max_length=20, choices=RECURRING_TYPES, default='none')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.title} - {self.amount} ({self.date})"

    @property
    def transaction_type(self):
        return 'Expense'

    def get_absolute_url(self):
        return reverse('finance:expense_detail', kwargs={'pk': self.pk})

class Income(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='incomes')
    title = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    category = models.ForeignKey(IncomeCategory, on_delete=models.SET_NULL, null=True, related_name='incomes')
    date = models.DateField()
    source = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.title} - {self.amount} ({self.date})"

    @property
    def transaction_type(self):
        return 'Income'

class Budget(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    month = models.PositiveIntegerField()  # 1-12
    year = models.PositiveIntegerField()
    category = models.ForeignKey(ExpenseCategory, on_delete=models.CASCADE, null=True, blank=True, related_name='budgets')
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.01)])
    alert_threshold = models.IntegerField(default=80)  # percentage
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'month', 'year', 'category']
        ordering = ['-year', '-month']
    
    def __str__(self):
        cat = self.category.name if self.category else 'Overall'
        return f"{self.user.username} - {cat} {self.month}/{self.year}: {self.amount}"
    
    @property
    def utilization(self):
        # Calculate utilization percentage
        expenses = self.user.expenses.filter(date__month=self.month, date__year=self.year)
        if self.category:
            expenses = expenses.filter(category=self.category)
        spent = expenses.aggregate(total=models.Sum('amount'))['total'] or 0
        return min((spent / self.amount * 100) if self.amount > 0 else 0, 100)


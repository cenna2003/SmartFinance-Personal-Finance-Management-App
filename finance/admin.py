from django.contrib import admin
from django.utils.html import format_html
from .models import Profile, ExpenseCategory, IncomeCategory, Expense, Income, Budget

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'currency_preference', 'monthly_saving_goal']
    list_filter = ['currency_preference']
    search_fields = ['user__username', 'phone']
    readonly_fields = ['profile_image_tag']
    
    def profile_image_tag(self, obj):
        if obj.profile_image:
            return format_html('<img src="{}" width="50" />', obj.profile_image.url)
        return '-'
    profile_image_tag.short_description = 'Profile Image'

@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon']
    search_fields = ['name']

@admin.register(IncomeCategory)
class IncomeCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon']
    search_fields = ['name']

# class ExpenseInline(admin.TabularInline):
#     model = Expense
#     extra = 0

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'amount', 'category', 'date', 'payment_method']
    list_filter = ['category', 'payment_method', 'date', 'is_recurring']
    search_fields = ['title', 'description']
    readonly_fields = ['created_at', 'updated_at']
#     inlines = [ExpenseInline]
    date_hierarchy = 'date'
    fieldsets = (
        ('Basic Info', {
            'fields': ('title', 'amount', 'category', 'date')
        }),
        ('Details', {
            'fields': ('payment_method', 'description', 'receipt_image', 'is_recurring', 'recurring_type')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

# class IncomeInline(admin.TabularInline):
#     model = Income
#     extra = 0

@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'amount', 'category', 'date']
    list_filter = ['category', 'date']
    search_fields = ['title', 'source']
    readonly_fields = ['created_at', 'updated_at']
#     inlines = [IncomeInline]
    date_hierarchy = 'date'

@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ['user', 'category', 'get_month_year', 'amount', 'utilization']
    list_filter = ['month', 'year', 'category']
    search_fields = ['user__username']
    readonly_fields = ['utilization']
    
    def get_month_year(self, obj):
        return f"{obj.month}/{obj.year}"
    get_month_year.short_description = 'Period'
    
    def utilization(self, obj):
        return f"{obj.utilization:.1f}%"
    utilization.short_description = 'Utilization'


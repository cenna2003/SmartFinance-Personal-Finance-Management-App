# SmartFinance ER Diagram

## Mermaid ER Diagram

```mermaid
erDiagram
    USER ||--|| PROFILE : has
    USER ||--o{ EXPENSE : creates
    USER ||--o{ INCOME : creates
    USER ||--o{ BUDGET : sets

    EXPENSE_CATEGORY ||--o{ EXPENSE : classifies
    INCOME_CATEGORY ||--o{ INCOME : classifies
    EXPENSE_CATEGORY ||--o{ BUDGET : limits

    USER {
        int id PK
        string username
        string email
        string password
    }

    PROFILE {
        int id PK
        int user_id FK
        string phone
        string profile_image
        string currency_preference
        decimal monthly_saving_goal
    }

    EXPENSE_CATEGORY {
        int id PK
        string name
        string icon
        text description
    }

    INCOME_CATEGORY {
        int id PK
        string name
        string icon
        text description
    }

    EXPENSE {
        int id PK
        int user_id FK
        int category_id FK
        string title
        decimal amount
        date date
        string payment_method
        text description
        string receipt_image
        boolean is_recurring
        string recurring_type
        datetime created_at
        datetime updated_at
    }

    INCOME {
        int id PK
        int user_id FK
        int category_id FK
        string title
        decimal amount
        date date
        string source
        text description
        datetime created_at
        datetime updated_at
    }

    BUDGET {
        int id PK
        int user_id FK
        int category_id FK
        int month
        int year
        decimal amount
        int alert_threshold
        datetime created_at
        datetime updated_at
    }
```

## Relationship Summary

- One `User` has one `Profile`
- One `User` can have many `Expenses`
- One `User` can have many `Income` records
- One `User` can have many `Budgets`
- One `ExpenseCategory` can be linked to many `Expenses`
- One `IncomeCategory` can be linked to many `Income` records
- One `ExpenseCategory` can be linked to many `Budgets`
- `Budget.category` is optional, so a budget can be category-specific or overall

## Notes

- The `User` table is Django's built-in authentication model.
- `Expense.category` uses `SET_NULL`, so an expense can remain even if its category is removed.
- `Income.category` uses `SET_NULL`, so an income record can remain even if its category is removed.
- `Budget.category` is optional and is used for either category budgets or overall monthly budgets.

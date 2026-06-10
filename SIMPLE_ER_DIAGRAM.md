# SmartFinance Simple ER Diagram

## Box-Style ER Diagram For PPT

```text
+-------------------+
|       USER        |
+-------------------+
| PK id             |
| username          |
| email             |
| password          |
+-------------------+
          |
          | 1 : 1
          v
+---------------------------+
|         PROFILE           |
+---------------------------+
| PK id                     |
| FK user_id               |
| phone                    |
| profile_image            |
| currency_preference      |
| monthly_saving_goal      |
+---------------------------+


+-------------------+          +----------------------+
| EXPENSE_CATEGORY  |          |   INCOME_CATEGORY    |
+-------------------+          +----------------------+
| PK id             |          | PK id                |
| name              |          | name                 |
| icon              |          | icon                 |
| description       |          | description          |
+-------------------+          +----------------------+
          |                                |
          | 1 : many                       | 1 : many
          v                                v
+---------------------------+    +---------------------------+
|         EXPENSE           |    |          INCOME           |
+---------------------------+    +---------------------------+
| PK id                     |    | PK id                     |
| FK user_id               |    | FK user_id               |
| FK category_id           |    | FK category_id           |
| title                    |    | title                    |
| amount                   |    | amount                   |
| date                     |    | date                     |
| payment_method           |    | source                   |
| description              |    | description              |
| receipt_image            |    | created_at               |
| is_recurring             |    | updated_at               |
| recurring_type           |    +---------------------------+
| created_at               |
| updated_at               |
+---------------------------+
          ^
          | many
          |
+-------------------+
|       USER        |
+-------------------+


+-------------------+
| EXPENSE_CATEGORY  |
+-------------------+
| PK id             |
| name              |
| icon              |
| description       |
+-------------------+
          |
          | 1 : many
          v
+---------------------------+
|          BUDGET           |
+---------------------------+
| PK id                     |
| FK user_id               |
| FK category_id (optional)|
| month                    |
| year                     |
| amount                   |
| alert_threshold          |
| created_at               |
| updated_at               |
+---------------------------+
          ^
          | many
          |
+-------------------+
|       USER        |
+-------------------+
```

## Very Short PPT Explanation

- `User` is the main account table.
- Each user has one `Profile`.
- A user can create many `Expenses`, `Income` records, and `Budgets`.
- `ExpenseCategory` organizes expenses.
- `IncomeCategory` organizes income.
- `Budget` can be linked to an expense category or used as an overall monthly budget.

## One-Line Presentation Version

“The SmartFinance database is centered around the user, with linked tables for profile, expenses, income, categories, and budgets, allowing the system to track transactions and calculate financial summaries.”

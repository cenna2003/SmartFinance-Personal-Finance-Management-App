from __future__ import annotations

from django import template

register = template.Library()


CATEGORY_THEME_KEYWORDS = {
    'food': 'food',
    'grocery': 'food',
    'dining': 'food',
    'restaurant': 'food',
    'transport': 'transport',
    'travel': 'transport',
    'bus': 'transport',
    'fuel': 'transport',
    'salary': 'income',
    'income': 'income',
    'freelance': 'income',
    'investment': 'income',
    'shopping': 'shopping',
    'shop': 'shopping',
    'fashion': 'shopping',
    'electronics': 'shopping',
    'bill': 'bills',
    'utility': 'bills',
    'electric': 'bills',
    'water': 'bills',
    'internet': 'bills',
    'health': 'health',
    'medical': 'health',
    'doctor': 'health',
    'education': 'education',
    'book': 'education',
    'course': 'education',
    'entertainment': 'entertainment',
    'movie': 'entertainment',
    'game': 'entertainment',
}


def _category_name(category) -> str:
    if not category:
        return ''
    return getattr(category, 'name', '') or str(category)


def _category_model_name(category) -> str:
    if not category:
        return ''
    meta = getattr(category, '_meta', None)
    return getattr(meta, 'model_name', '') if meta else ''


def _normalize_icon(icon_value: str) -> str:
    raw = (icon_value or '').strip()
    if not raw:
        return 'bi bi-tag'

    raw = raw.replace('_', '-').replace('bi-bi-', 'bi-').replace('bi bi-', 'bi-')
    classes = [part for part in raw.split() if part]

    if 'bi' in classes and any(part.startswith('bi-') for part in classes):
        icon_name = next(part for part in classes if part.startswith('bi-'))
        return f'bi {icon_name}'

    if raw.startswith('bi-'):
        return f'bi {raw}'

    if raw.startswith('fa'):
        return raw

    if raw.startswith('fa-'):
        return f'fa-solid {raw}'

    return 'bi bi-tag'


@register.filter
def category_icon_class(category) -> str:
    icon_value = getattr(category, 'icon', '') if category else ''
    return _normalize_icon(icon_value)


@register.filter
def category_theme(category) -> str:
    model_name = _category_model_name(category)
    if model_name == 'incomecategory':
        return 'income'

    name = _category_name(category).lower()
    for keyword, theme in CATEGORY_THEME_KEYWORDS.items():
        if keyword in name:
            return theme
    return 'neutral'

from django.http import HttpResponse
from django.db.models import Sum
from django.utils.dateparse import parse_date
from io import BytesIO
from csv import DictWriter
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..models import Profile

class ReportService:
    def __init__(self, user):
        self.user = user

    def _sort_transactions(self, transactions):
        transactions.sort(
            key=lambda txn: (txn.date, getattr(txn, 'created_at', None)),
            reverse=True,
        )
        return transactions

    def _format_pdf_currency(self, currency, amount):
        safe_currency = (currency or '').strip()
        if safe_currency in {'₹', 'â‚¹'}:
            safe_currency = 'Rs. '
        return f"{safe_currency}{amount:.2f}"

    def _build_transaction_list(self, expenses, incomes):
        transactions = list(expenses) + list(incomes)
        return self._sort_transactions(transactions)

    def _normalize_date_range(self, start_date=None, end_date=None):
        if isinstance(start_date, str):
            start_date = parse_date(start_date)
        if isinstance(end_date, str):
            end_date = parse_date(end_date)

        if start_date and end_date and start_date > end_date:
            start_date, end_date = end_date, start_date

        return start_date, end_date

    def _get_filtered_querysets(self, start_date=None, end_date=None):
        start_date, end_date = self._normalize_date_range(start_date, end_date)

        expenses = self.user.expenses.select_related('category')
        incomes = self.user.incomes.select_related('category')

        if start_date:
            expenses = expenses.filter(date__gte=start_date)
            incomes = incomes.filter(date__gte=start_date)

        if end_date:
            expenses = expenses.filter(date__lte=end_date)
            incomes = incomes.filter(date__lte=end_date)

        return expenses, incomes, start_date, end_date

    def get_report_data(self, start_date=None, end_date=None):
        expenses, incomes, start_date, end_date = self._get_filtered_querysets(start_date, end_date)

        total_expenses = expenses.aggregate(total=Sum('amount'))['total'] or 0
        total_income = incomes.aggregate(total=Sum('amount'))['total'] or 0

        recent_expenses = list(expenses.order_by('-date', '-created_at')[:15])
        recent_incomes = list(incomes.order_by('-date', '-created_at')[:15])
        transactions = self._build_transaction_list(recent_expenses, recent_incomes)

        if start_date and end_date:
            period_label = f"{start_date.strftime('%b %d, %Y')} to {end_date.strftime('%b %d, %Y')}"
        elif start_date:
            period_label = f"From {start_date.strftime('%b %d, %Y')}"
        elif end_date:
            period_label = f"Up to {end_date.strftime('%b %d, %Y')}"
        else:
            period_label = "All time"

        return {
            'report_stats': {
                'total_income': total_income,
                'total_expenses': total_expenses,
                'net_savings': total_income - total_expenses,
            },
            'report_transactions': transactions[:10],
            'transaction_count': expenses.count() + incomes.count(),
            'period_label': period_label,
            'start_date': start_date,
            'end_date': end_date,
            'start_date_value': start_date.isoformat() if start_date else '',
            'end_date_value': end_date.isoformat() if end_date else '',
            'has_active_filter': bool(start_date or end_date),
        }

    def export_csv(self, start_date=None, end_date=None):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="smartfinance_report.csv"'

        expenses, incomes, _, _ = self._get_filtered_querysets(start_date, end_date)
        expenses = expenses.values('title', 'amount', 'category__name', 'date', 'payment_method')
        incomes = incomes.values('title', 'amount', 'category__name', 'date', 'source')

        writer = DictWriter(response, fieldnames=['type', 'title', 'amount', 'category', 'date', 'method/source'])
        writer.writeheader()

        for expense in expenses:
            writer.writerow({
                'type': 'Expense',
                'title': expense['title'],
                'amount': expense['amount'],
                'category': expense['category__name'],
                'date': expense['date'],
                'method/source': expense['payment_method'],
            })
        
        for income in incomes:
            writer.writerow({
                'type': 'Income',
                'title': income['title'],
                'amount': income['amount'],
                'category': income['category__name'],
                'date': income['date'],
                'method/source': income['source'],
            })

        return response

    def export_pdf(self, start_date=None, end_date=None):
        buffer = BytesIO()
        profile, _ = Profile.objects.get_or_create(user=self.user)
        currency = profile.currency_preference
        report_data = self.get_report_data(start_date, end_date)
        report_stats = report_data['report_stats']
        expenses, incomes, _, _ = self._get_filtered_querysets(start_date, end_date)
        all_transactions = self._build_transaction_list(
            expenses.order_by('-date', '-created_at'),
            incomes.order_by('-date', '-created_at'),
        )

        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            leftMargin=14 * mm,
            rightMargin=14 * mm,
            topMargin=16 * mm,
            bottomMargin=14 * mm,
            title="SmartFinance Report",
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Title'],
            fontName='Helvetica-Bold',
            fontSize=22,
            leading=26,
            textColor=colors.HexColor('#102A43'),
            spaceAfter=4,
        )
        meta_style = ParagraphStyle(
            'ReportMeta',
            parent=styles['BodyText'],
            fontName='Helvetica',
            fontSize=9,
            leading=12,
            textColor=colors.HexColor('#52606D'),
        )
        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=14,
            textColor=colors.HexColor('#102A43'),
            spaceAfter=6,
        )
        summary_label_style = ParagraphStyle(
            'SummaryLabel',
            parent=styles['BodyText'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor('#486581'),
            uppercase=True,
        )
        summary_value_style = ParagraphStyle(
            'SummaryValue',
            parent=styles['BodyText'],
            fontName='Helvetica-Bold',
            fontSize=14,
            leading=16,
            textColor=colors.HexColor('#102A43'),
        )
        table_header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['BodyText'],
            fontName='Helvetica-Bold',
            fontSize=8.5,
            leading=10,
            textColor=colors.white,
        )
        table_cell_style = ParagraphStyle(
            'TableCell',
            parent=styles['BodyText'],
            fontName='Helvetica',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor('#102A43'),
        )
        amount_positive_style = ParagraphStyle(
            'AmountPositive',
            parent=table_cell_style,
            alignment=2,
            textColor=colors.HexColor('#127C56'),
            fontName='Helvetica-Bold',
        )
        amount_negative_style = ParagraphStyle(
            'AmountNegative',
            parent=table_cell_style,
            alignment=2,
            textColor=colors.HexColor('#C0392B'),
            fontName='Helvetica-Bold',
        )

        story = []
        generated_on = datetime.now().strftime('%Y-%m-%d %H:%M')

        story.append(Paragraph('SmartFinance Report', title_style))
        story.append(Paragraph(
            f"Generated on {generated_on} | Period: {escape(report_data['period_label'])}",
            meta_style,
        ))
        story.append(Spacer(1, 8))

        summary_data = [[
            Paragraph('INCOME', summary_label_style),
            Paragraph('EXPENSES', summary_label_style),
            Paragraph('NET SAVINGS', summary_label_style),
            Paragraph('TRANSACTIONS', summary_label_style),
        ], [
            Paragraph(self._format_pdf_currency(currency, report_stats['total_income']), summary_value_style),
            Paragraph(self._format_pdf_currency(currency, report_stats['total_expenses']), summary_value_style),
            Paragraph(self._format_pdf_currency(currency, report_stats['net_savings']), summary_value_style),
            Paragraph(str(report_data['transaction_count']), summary_value_style),
        ]]
        summary_table = Table(summary_data, colWidths=[64 * mm, 64 * mm, 64 * mm, 50 * mm], hAlign='LEFT')
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#D9EAFD')),
            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#F8FBFF')),
            ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#BCCCDC')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#D9E2EC')),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 12))

        story.append(Paragraph('All Transactions', section_style))

        table_rows = [[
            Paragraph('Date', table_header_style),
            Paragraph('Type', table_header_style),
            Paragraph('Title', table_header_style),
            Paragraph('Category', table_header_style),
            Paragraph('Source / Method', table_header_style),
            Paragraph('Amount', table_header_style),
        ]]

        if all_transactions:
            for transaction in all_transactions:
                category_name = getattr(getattr(transaction, 'category', None), 'name', '') or 'Uncategorized'
                detail_value = getattr(transaction, 'source', '') or getattr(transaction, 'payment_method', '') or '-'
                amount_style = amount_negative_style if transaction.transaction_type == 'Expense' else amount_positive_style
                amount_prefix = '-' if transaction.transaction_type == 'Expense' else ''

                table_rows.append([
                    Paragraph(transaction.date.strftime('%b %d, %Y'), table_cell_style),
                    Paragraph(transaction.transaction_type, table_cell_style),
                    Paragraph(escape(transaction.title), table_cell_style),
                    Paragraph(escape(category_name), table_cell_style),
                    Paragraph(escape(str(detail_value).replace('_', ' ').title()), table_cell_style),
                    Paragraph(
                        f"{amount_prefix}{escape(self._format_pdf_currency(currency, transaction.amount))}",
                        amount_style,
                    ),
                ])
        else:
            table_rows.append([
                Paragraph('No transactions found for this period.', table_cell_style),
                Paragraph('-', table_cell_style),
                Paragraph('-', table_cell_style),
                Paragraph('-', table_cell_style),
                Paragraph('-', table_cell_style),
                Paragraph('-', table_cell_style),
            ])

        transaction_table = LongTable(
            table_rows,
            repeatRows=1,
            colWidths=[28 * mm, 24 * mm, 62 * mm, 44 * mm, 50 * mm, 34 * mm],
        )
        transaction_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#123B64')),
            ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#BCCCDC')),
            ('INNERGRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#D9E2EC')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 7),
            ('RIGHTPADDING', (0, 0), (-1, -1), 7),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FBFF')]),
        ]))
        story.append(transaction_table)

        def draw_page_frame(pdf_canvas, pdf_doc):
            pdf_canvas.saveState()
            pdf_canvas.setStrokeColor(colors.HexColor('#D9E2EC'))
            pdf_canvas.setLineWidth(0.6)
            pdf_canvas.line(pdf_doc.leftMargin, pdf_doc.height + pdf_doc.topMargin + 4, pdf_doc.pagesize[0] - pdf_doc.rightMargin, pdf_doc.height + pdf_doc.topMargin + 4)
            pdf_canvas.setFont('Helvetica', 9)
            pdf_canvas.setFillColor(colors.HexColor('#7B8794'))
            pdf_canvas.drawRightString(
                pdf_doc.pagesize[0] - pdf_doc.rightMargin,
                8 * mm,
                f"Page {pdf_canvas.getPageNumber()}",
            )
            pdf_canvas.restoreState()

        doc.build(story, onFirstPage=draw_page_frame, onLaterPages=draw_page_frame)
        buffer.seek(0)

        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="smartfinance_report.pdf"'
        return response


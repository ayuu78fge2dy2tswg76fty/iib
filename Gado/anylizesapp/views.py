from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Sum, Count, F, ExpressionWrapper, DecimalField, Q
from django.db import models
from django.utils import timezone
from datetime import timedelta
from adminapp.decorators import super_admin_required
from productapp.models import Product
from ordersapp.models import Order, OrderItem
from usersapp.models import userka
from loadapp.models import Loan, LoanTransaction
from catogories.models import Category
from qarashad.models import Expense, BusinessGoal

@super_admin_required
def analytics_dashboard(request):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    if int(admin.id) != 1:
        messages.error(request, "Restricted: Only Super Star Admin can view Analytics.")
        return redirect('admin_dashboard')
    
    if not admin.is_superuser:
        messages.error(request, "Only Super Administrators can access Premier Analytics.")
        return redirect('admin_dashboard')

    # ===== ADVANCED FINANCIAL CALCULATIONS =====
    
    # 1. TOTAL REVENUE (Only from DELIVERED orders)
    # Revenue = Sum of all delivered order totals
    delivered_orders = Order.objects.filter(status='delivered')
    total_revenue = delivered_orders.aggregate(total=Sum('total_price'))['total'] or 0
    
    # 2. COST OF GOODS SOLD (COGS)
    # COGS = Sum(original_price * quantity) for all delivered order items
    cogs = OrderItem.objects.filter(order__status='delivered').aggregate(
        cost=Sum(F('product__original_price') * F('quantity'), output_field=DecimalField())
    )['cost'] or 0
    
    # 3. GROSS PROFIT
    # Gross Profit = Revenue - COGS
    # Alternative: Sum((selling_price - cost_price) * quantity) for delivered items
    gross_profit = OrderItem.objects.filter(order__status='delivered').aggregate(
        profit=Sum(
            (F('price_at_order') - F('product__original_price')) * F('quantity'),
            output_field=DecimalField()
        )
    )['profit'] or 0
    
    # ADVANCED LOGIC: Include profit from DELETED orders that moved to Loans
    # Only count if the Loan status is 'DELIVERED' or 'PAID'
    loan_gross_profit = Loan.objects.filter(
        status__in=['DELIVERED', 'PAID']
    ).aggregate(
        profit=Sum(
            (F('price_at_loan') - F('product__original_price')) * F('quantity'),
            output_field=DecimalField()
        )
    )['profit'] or 0
    
    gross_profit += loan_gross_profit

    # Validation: Gross Profit should equal Revenue - COGS
    calculated_gross = total_revenue - cogs + loan_gross_profit
    
    # 4. OPERATIONAL EXPENSES (Only PAID expenses to reflect actual cash outflow)
    paid_expenses = Expense.objects.filter(payment_status='paid').aggregate(total=Sum('amount'))['total'] or 0
    pending_expenses = Expense.objects.filter(payment_status='pending').aggregate(total=Sum('amount'))['total'] or 0
    total_expenses = paid_expenses + pending_expenses
    
    # 5. NET PROFIT
    # Net Profit = Gross Profit - Total Expenses
    net_profit = gross_profit - paid_expenses  # Only subtract paid expenses for accurate cash position
    net_profit_accrual = gross_profit - total_expenses  # Accrual-basis accounting
    
    # 6. INVENTORY VALUATION (Current stock value at cost)
    inventory_val = Product.objects.filter(quantity__gt=0).aggregate(
        total_value=Sum(F('quantity') * F('original_price'), output_field=DecimalField())
    )['total_value'] or 0
    
    # 7. LOAN EXPOSURE & PERFORMANCE
    # Loan Exposure = Total amount of UNPAID, OVERDUE and SHIPPED (not yet delivered/paid) loan transactions
    loan_exposure = LoanTransaction.objects.filter(
        status__in=['UNPAID', 'OVERDUE', 'SHIPPED']
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    total_loan_debt = LoanTransaction.objects.aggregate(total=Sum('total_amount'))['total'] or 0
    paid_loan_amount = LoanTransaction.objects.filter(status='PAID').aggregate(total=Sum('total_amount'))['total'] or 0
    
    # Net Position (Formula: Net Profit + Paid Loans - Loan Exposure)
    # As explicitly requested by user
    net_profit_loan_adjusted = net_profit + paid_loan_amount - loan_exposure

    # Recent Unpaid Transactions for Modal
    recent_unpaid_loans = LoanTransaction.objects.filter(
        status__in=['UNPAID', 'OVERDUE', 'SHIPPED']
    ).order_by('-created_at')[:10]

    # 8. Orders & Customer Metrics
    total_orders = Order.objects.count()
    completed_orders = delivered_orders.count()
    pending_orders = Order.objects.filter(status='pending').count()
    total_customers = userka.objects.count()

    # 9. Sales Trends (Last 30 Days) with daily expense tracking
    today = timezone.now().date()
    labels = []
    revenue_data = []
    profit_data = []
    
    for i in range(29, -1, -1):
        day = today - timedelta(days=i)
        labels.append(day.strftime('%b %d'))
        
        # Daily revenue
        day_revenue = Order.objects.filter(
            status='delivered', 
            order_date__date=day
        ).aggregate(total=Sum('total_price'))['total'] or 0
        revenue_data.append(float(day_revenue))
        
        # Daily gross profit
        day_gross = OrderItem.objects.filter(
            order__status='delivered', 
            order__order_date__date=day
        ).aggregate(
            profit=Sum(
                (F('price_at_order') - F('product__original_price')) * F('quantity'), 
                output_field=DecimalField()
            )
        )['profit'] or 0
        
        # Daily expenses
        day_expenses = Expense.objects.filter(
            date=day,
            payment_status='paid'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Daily net profit
        day_net = day_gross - day_expenses
        profit_data.append(float(day_net))

    # 10. Category Performance (only count delivered orders)
    categories = Category.objects.annotate(
        product_count=Count('products'),
        total_sold=Sum('products__orderitem__quantity', filter=models.Q(products__orderitem__order__status='delivered')),
        total_revenue=Sum(
            F('products__orderitem__quantity') * F('products__orderitem__price_at_order'),
            filter=models.Q(products__orderitem__order__status='delivered')
        )
    ).order_by('-total_sold')

    # 11. DETAILED BREAKDOWN FOR MODAL
    # Top revenue-generating products
    top_products = OrderItem.objects.filter(
        order__status='delivered'
    ).values(
        'product__name', 'product__category__name'
    ).annotate(
        total_revenue=Sum(F('quantity') * F('price_at_order')),
        total_profit=Sum((F('price_at_order') - F('product__original_price')) * F('quantity'), output_field=DecimalField()),
        items_sold=Sum('quantity')
    ).order_by('-total_revenue')[:15]

    # Revenue by Payment Method
    payment_revenue = Order.objects.filter(status='delivered').values('payment_method').annotate(
        total=Sum('total_price'),
        count=Count('id')
    ).order_by('-total')

    # Top Customers by spending
    top_customers = Order.objects.filter(status='delivered').values(
        'user__username', 'phone_number'
    ).annotate(
        total_spent=Sum('total_price'),
        order_count=Count('id')
    ).order_by('-total_spent')[:10]

    # Expense breakdown by category
    expense_breakdown = Expense.objects.filter(
        payment_status='paid'
    ).values('category').annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('-total')

    # Format expense breakdown with readable names
    expense_by_category = []
    for item in expense_breakdown:
        category_name = dict(Expense.CATEGORY_CHOICES).get(item['category'], item['category'])
        expense_by_category.append({
            'category': category_name,
            'total': item['total'],
            'count': item['count']
        })
    
    # Average Order Value
    avg_order_value = total_revenue / completed_orders if completed_orders > 0 else 0

    context = {
        'admin': admin,
        'metrics': {
            'revenue': total_revenue,
            'cogs': cogs,
            'inventory_valuation': inventory_val,
            'gross_profit': gross_profit,
            'net_profit': net_profit,
            'net_profit_accrual': net_profit_accrual,
            'expenses': paid_expenses,
            'pending_expenses': pending_expenses,
            'total_expenses': total_expenses,
            'loan_exposure': loan_exposure,
            'total_loan_debt': total_loan_debt,
            'paid_loan_amount': paid_loan_amount,
            'net_profit_loan_adjusted': net_profit_loan_adjusted,
            'total_orders': total_orders,
            'completed_orders': completed_orders,
            'pending_orders': pending_orders,
            'total_customers': total_customers,
            'avg_order_value': avg_order_value,
        },
        'charts': {
            'labels': labels,
            'revenue': revenue_data,
            'profit': profit_data,
        },
        'categories': categories,
        'top_products': top_products,
        'payment_revenue': payment_revenue,
        'top_customers': top_customers,
        'recent_unpaid_loans': recent_unpaid_loans,
        'expense_breakdown': expense_breakdown,
        'missing_cost_info': Product.objects.filter(original_price=0, quantity__gt=0).count(),
        'title': 'Premier Business Intelligence'
    }
    return render(request, 'anylizesapp/dashboard.html', context)

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, PieChart, LineChart, Reference

@super_admin_required
def export_analytics_excel(request):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    if int(admin.id) != 1:
        messages.error(request, "Restricted: Only Super Star Admin can export Analytics.")
        return redirect('admin_dashboard')

    # Create workbook with multiple sheets
    wb = Workbook()
    
    # ===== SHEET 1: Executive Summary =====
    ws1 = wb.active
    ws1.title = "Executive Summary"

    # Premier Styling
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=12)
    title_font = Font(bold=True, size=18, color="6366F1")
    subtitle_font = Font(bold=True, size=14, color="475569")
    value_font = Font(size=11)
    border = Border(
        left=Side(style='thin', color='E2E8F0'),
        right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'),
        bottom=Side(style='thin', color='E2E8F0')
    )

    # Title Section
    ws1['A1'] = "GADO STORE"
    ws1['A1'].font = Font(bold=True, size=24, color="1E293B")
    ws1['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws1.merge_cells('A1:F1')
    ws1.row_dimensions[1].height = 30
    
    ws1['A2'] = "PREMIER BUSINESS ANALYTICS REPORT"
    ws1['A2'].font = title_font
    ws1['A2'].alignment = Alignment(horizontal='center', vertical='center')
    ws1.merge_cells('A2:F2')
    
    ws1['A3'] = f"Generated: {timezone.now().strftime('%B %d, %Y at %I:%M %p')}"
    ws1['A3'].alignment = Alignment(horizontal='center')
    ws1['A3'].font = Font(italic=True, color="64748B")
    ws1.merge_cells('A3:F3')

    # Financial Metrics with enhanced styling
    row = 5
    ws1[f'A{row}'] = "FINANCIAL OVERVIEW"
    ws1[f'A{row}'].font = subtitle_font
    ws1.merge_cells(f'A{row}:B{row}')
    
    row += 1
    metrics_data = [
        ("Total Revenue", Order.objects.filter(status='delivered').aggregate(Sum('total_price'))['total_price__sum'] or 0),
        ("Inventory Valuation", Product.objects.all().aggregate(total_value=Sum(F('quantity') * F('original_price'), output_field=DecimalField()))['total_value'] or 0),
        ("Gross Profit", OrderItem.objects.filter(order__status='delivered').aggregate(profit=Sum((F('price_at_order') - F('product__original_price')) * F('quantity'), output_field=DecimalField()))['profit'] or 0),
        ("Total Expenses", Expense.objects.aggregate(Sum('amount'))['amount__sum'] or 0),
        ("Loan Exposure", Loan.objects.filter(status='UNPAID').aggregate(Sum('total_amount'))['total_amount__sum'] or 0),
    ]
    
    for label, value in metrics_data:
        ws1[f'A{row}'] = label
        ws1[f'A{row}'].font = Font(bold=True, size=11)
        ws1[f'A{row}'].fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
        ws1[f'B{row}'] = float(value)
        ws1[f'B{row}'].number_format = '"$"#,##0.00'
        ws1[f'B{row}'].font = Font(size=11)
        ws1[f'B{row}'].alignment = Alignment(horizontal='right')
        ws1[f'A{row}'].border = border
        ws1[f'B{row}'].border = border
        row += 1

    # Net Profit
    gross_profit = metrics_data[2][1]
    expenses = metrics_data[3][1]
    net_profit = gross_profit - expenses
    ws1[f'A{row}'] = "NET PROFIT"
    ws1[f'A{row}'].font = Font(bold=True, size=12, color="10B981")
    ws1[f'A{row}'].fill = PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
    ws1[f'B{row}'] = float(net_profit)
    ws1[f'B{row}'].number_format = '"$"#,##0.00'
    ws1[f'B{row}'].font = Font(bold=True, size=12, color="10B981")
    ws1[f'B{row}'].alignment = Alignment(horizontal='right')
    ws1[f'B{row}'].fill = PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
    ws1[f'A{row}'].border = border
    ws1[f'B{row}'].border = border

    # Column widths
    ws1.column_dimensions['A'].width = 25
    ws1.column_dimensions['B'].width = 20

    # ===== SHEET 2: Category Performance with Chart =====
    ws2 = wb.create_sheet("Category Analysis")
    
    ws2['A1'] = "CATEGORY PERFORMANCE ANALYSIS"
    ws2['A1'].font = title_font
    ws2['A1'].alignment = Alignment(horizontal='center')
    ws2.merge_cells('A1:E1')
    
    row = 3
    headers = ["Category", "Total Products", "Items Sold", "Revenue", "Avg. Price"]
    for col_num, header in enumerate(headers, 1):
        cell = ws2.cell(row=row, column=col_num)
        cell.value = header
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border

    categories = Category.objects.annotate(
        product_count=Count('products'),
        total_sold=Sum('products__orderitem__quantity'),
        total_revenue=Sum(F('products__orderitem__quantity') * F('products__orderitem__price_at_order'))
    ).order_by('-total_sold')

    row += 1
    chart_start_row = row
    for cat in categories:
        ws2[f'A{row}'] = cat.name
        ws2[f'B{row}'] = cat.product_count or 0
        ws2[f'C{row}'] = cat.total_sold or 0
        ws2[f'D{row}'] = float(cat.total_revenue or 0)
        ws2[f'D{row}'].number_format = '"$"#,##0.00'
        ws2[f'E{row}'] = float((cat.total_revenue or 0) / (cat.total_sold or 1))
        ws2[f'E{row}'].number_format = '"$"#,##0.00'
        
        for col in range(1, 6):
            cell = ws2.cell(row=row, column=col)
            cell.border = border
            cell.alignment = Alignment(horizontal='center' if col <= 3 else 'right')
        row += 1
    
    chart_end_row = row - 1

    # Add Pie Chart for Revenue Distribution
    if chart_end_row >= chart_start_row:
        pie = PieChart()
        labels = Reference(ws2, min_col=1, min_row=chart_start_row, max_row=chart_end_row)
        data = Reference(ws2, min_col=4, min_row=chart_start_row, max_row=chart_end_row)
        pie.add_data(data, titles_from_data=False)
        pie.set_categories(labels)
        pie.title = "Revenue by Category"
        pie.height = 10
        pie.width = 15
        ws2.add_chart(pie, "G3")

        # Add Bar Chart for Items Sold
        bar = BarChart()
        bar.type = "col"
        bar.style = 10
        bar.title = "Items Sold by Category"
        bar.y_axis.title = 'Quantity'
        bar.x_axis.title = 'Category'
        
        data = Reference(ws2, min_col=3, min_row=chart_start_row-1, max_row=chart_end_row)
        cats = Reference(ws2, min_col=1, min_row=chart_start_row, max_row=chart_end_row)
        bar.add_data(data, titles_from_data=True)
        bar.set_categories(cats)
        bar.height = 10
        bar.width = 15
        ws2.add_chart(bar, "G20")

    # Column widths
    for col in ['A', 'B', 'C', 'D', 'E']:
        ws2.column_dimensions[col].width = 18

    # ===== SHEET 3: Sales Trends =====
    ws3 = wb.create_sheet("Sales Trends")
    
    ws3['A1'] = "30-DAY SALES PERFORMANCE"
    ws3['A1'].font = title_font
    ws3['A1'].alignment = Alignment(horizontal='center')
    ws3.merge_cells('A1:C1')
    
    # Generate daily data
    today = timezone.now().date()
    row = 3
    ws3['A3'] = "Date"
    ws3['B3'] = "Revenue"
    ws3['C3'] = "Orders"
    for col in ['A', 'B', 'C']:
        ws3[f'{col}3'].font = header_font
        ws3[f'{col}3'].fill = header_fill
        ws3[f'{col}3'].alignment = Alignment(horizontal='center')
        ws3[f'{col}3'].border = border
    
    row = 4
    for i in range(29, -1, -1):
        day = today - timedelta(days=i)
        day_orders = Order.objects.filter(status='delivered', order_date__date=day)
        day_revenue = day_orders.aggregate(Sum('total_price'))['total_price__sum'] or 0
        
        ws3[f'A{row}'] = day.strftime('%Y-%m-%d')
        ws3[f'B{row}'] = float(day_revenue)
        ws3[f'B{row}'].number_format = '"$"#,##0.00'
        ws3[f'C{row}'] = day_orders.count()
        
        for col in ['A', 'B', 'C']:
            ws3[f'{col}{row}'].border = border
            ws3[f'{col}{row}'].alignment = Alignment(horizontal='center' if col == 'A' else 'right')
        row += 1

    # Add Line Chart
    line = LineChart()
    line.title = "Revenue Trend (Last 30 Days)"
    line.style = 13
    line.y_axis.title = 'Revenue ($)'
    line.x_axis.title = 'Date'
    
    data = Reference(ws3, min_col=2, min_row=3, max_row=row-1)
    dates = Reference(ws3, min_col=1, min_row=4, max_row=row-1)
    line.add_data(data, titles_from_data=True)
    line.set_categories(dates)
    line.height = 12
    line.width = 20
    ws3.add_chart(line, "E3")

    ws3.column_dimensions['A'].width = 15
    ws3.column_dimensions['B'].width = 15
    ws3.column_dimensions['C'].width = 12

    # Generate response
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="Gado_Premier_Analytics_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
    wb.save(response)
    return response

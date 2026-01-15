from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from adminapp.decorators import super_admin_required
from .models import Expense
from django.db.models import Q

@super_admin_required
def expense_list(request):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    if int(admin.id) != 1:
        messages.error(request, "Restricted: Only Super Star Admin can view Expenses.")
        return redirect('admin_dashboard')

    search_query = request.GET.get('q')
    if search_query:
        expenses = Expense.objects.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__icontains=search_query) |
            Q(vendor__icontains=search_query)
        ).order_by('-date')
    else:
        expenses = Expense.objects.all().order_by('-date')
        
    return render(request, 'qarashad/expenses.html', {'expenses': expenses, 'admin': admin, 'title': 'Premier Business Expenses'})

@super_admin_required
def expense_add(request):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    if int(admin.id) != 1:
        messages.error(request, "Restricted.")
        return redirect('expense_list')

    if request.method == 'POST':
        title = request.POST.get('title')
        category = request.POST.get('category')
        amount = request.POST.get('amount')
        vendor = request.POST.get('vendor')
        payment_status = request.POST.get('payment_status')
        payment_method = request.POST.get('payment_method')
        reference_no = request.POST.get('reference_no')
        receipt = request.FILES.get('receipt')
        description = request.POST.get('description')
        
        Expense.objects.create(
            title=title, 
            category=category, 
            amount=amount, 
            vendor=vendor,
            payment_status=payment_status,
            payment_method=payment_method,
            reference_no=reference_no,
            receipt=receipt,
            description=description
        )
        messages.success(request, "Premier expense recorded successfully.")
        return redirect('expense_list')
    
    admin = get_object_or_404(User, id=request.session['admin_id'])
    context = {
        'categories': Expense.CATEGORY_CHOICES,
        'statuses': Expense.STATUS_CHOICES,
        'methods': Expense.METHOD_CHOICES,
        'admin': admin,
        'title': 'Record Premier Expense'
    }
    return render(request, 'qarashad/expense_form.html', context)

@super_admin_required
def expense_edit(request, id):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    if int(admin.id) != 1:
        messages.error(request, "Restricted.")
        return redirect('expense_list')

    expense = get_object_or_404(Expense, id=id)
    if request.method == 'POST':
        expense.title = request.POST.get('title')
        expense.category = request.POST.get('category')
        expense.amount = request.POST.get('amount')
        expense.vendor = request.POST.get('vendor')
        expense.payment_status = request.POST.get('payment_status')
        expense.payment_method = request.POST.get('payment_method')
        expense.reference_no = request.POST.get('reference_no')
        if request.FILES.get('receipt'):
            expense.receipt = request.FILES.get('receipt')
        expense.description = request.POST.get('description')
        expense.save()
        messages.success(request, "Expense updated successfully.")
        return redirect('expense_list')
    
    admin = get_object_or_404(User, id=request.session['admin_id'])
    context = {
        'expense': expense,
        'categories': Expense.CATEGORY_CHOICES,
        'statuses': Expense.STATUS_CHOICES,
        'methods': Expense.METHOD_CHOICES,
        'admin': admin,
        'title': 'Edit Expense'
    }
    return render(request, 'qarashad/expense_form.html', context)

@super_admin_required
def expense_delete(request, id):
    expense = get_object_or_404(Expense, id=id)
    expense.delete()
    messages.success(request, "Expense deleted.")
    return redirect('expense_list')

from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Sum, Count
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import PieChart, BarChart, Reference

@super_admin_required
def export_expenses_excel(request):
    admin = get_object_or_404(User, id=request.session['admin_id'])
    
    if int(admin.id) != 1:
        messages.error(request, "Restricted: Only Super Star Admin can export Expenses.")
        return redirect('admin_dashboard')

    # Create workbook
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "Expense Details"

    # Premier Styling
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    title_font = Font(bold=True, size=18, color="EF4444")
    subtitle_font = Font(bold=True, size=14, color="475569")
    border = Border(
        left=Side(style='thin', color='E2E8F0'),
        right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'),
        bottom=Side(style='thin', color='E2E8F0')
    )

    # Title
    ws1['A1'] = "GADO STORE"
    ws1['A1'].font = Font(bold=True, size=24, color="1E293B")
    ws1['A1'].alignment = Alignment(horizontal='center')
    ws1.merge_cells('A1:H1')
    ws1.row_dimensions[1].height = 30
    
    ws1['A2'] = "OPERATIONAL EXPENSES REPORT"
    ws1['A2'].font = title_font
    ws1['A2'].alignment = Alignment(horizontal='center', vertical='center')
    ws1.merge_cells('A1:H1')
    ws1['A3'] = f"Generated: {timezone.now().strftime('%B %d, %Y at %I:%M %p')}"
    ws1['A3'].alignment = Alignment(horizontal='center')
    ws1['A3'].font = Font(italic=True, color="64748B")
    ws1.merge_cells('A3:H3')

    # Headers
    row = 5
    headers = ["Date", "Reference #", "Title", "Vendor", "Category", "Status", "Method", "Amount"]
    for col_num, header in enumerate(headers, 1):
        cell = ws1.cell(row=row, column=col_num)
        cell.value = header
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border

    # Data
    expenses = Expense.objects.all().order_by('-date')
    row += 1
    total_amount = 0
    
    for exp in expenses:
        ws1[f'A{row}'] = exp.date.strftime('%Y-%m-%d')
        ws1[f'B{row}'] = exp.reference_no or "---"
        ws1[f'C{row}'] = exp.title
        ws1[f'D{row}'] = exp.vendor or "Direct Payment"
        ws1[f'E{row}'] = exp.get_category_display()
        ws1[f'F{row}'] = exp.get_payment_status_display()
        ws1[f'G{row}'] = exp.get_payment_method_display()
        ws1[f'H{row}'] = float(exp.amount)
        ws1[f'H{row}'].number_format = '"$"#,##0.00'
        
        # Styling
        for col in range(1, 9):
            cell = ws1.cell(row=row, column=col)
            cell.border = border
            cell.alignment = Alignment(horizontal='center' if col < 8 else 'right', vertical='center')
            
            # Status color coding
            if col == 6:  # Status column
                if exp.payment_status == 'paid':
                    cell.fill = PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
                    cell.font = Font(color="10B981", bold=True)
                elif exp.payment_status == 'pending':
                    cell.fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
                    cell.font = Font(color="F59E0B", bold=True)
        
        total_amount += exp.amount
        row += 1

    # Total Row
    row += 1
    ws1[f'G{row}'] = "TOTAL EXPENSES:"
    ws1[f'G{row}'].font = Font(bold=True, size=12)
    ws1[f'G{row}'].alignment = Alignment(horizontal='right')
    ws1[f'H{row}'] = float(total_amount)
    ws1[f'H{row}'].number_format = '"$"#,##0.00'
    ws1[f'H{row}'].font = Font(bold=True, size=12, color="EF4444")
    ws1[f'H{row}'].fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
    ws1[f'H{row}'].alignment = Alignment(horizontal='right')

    # Column widths
    ws1.column_dimensions['A'].width = 12
    ws1.column_dimensions['B'].width = 15
    ws1.column_dimensions['C'].width = 30
    ws1.column_dimensions['D'].width = 20
    ws1.column_dimensions['E'].width = 18
    ws1.column_dimensions['F'].width = 12
    ws1.column_dimensions['G'].width = 15
    ws1.column_dimensions['H'].width = 15

    # ===== SHEET 2: Expense Analytics =====
    ws2 = wb.create_sheet("Expense Analytics")
    
    ws2['A1'] = "EXPENSE BREAKDOWN & ANALYSIS"
    ws2['A1'].font = title_font
    ws2['A1'].alignment = Alignment(horizontal='center')
    ws2.merge_cells('A1:D1')
    
    # Category Summary
    row = 3
    ws2['A3'] = "By Category"
    ws2['A3'].font = subtitle_font
    
    row = 4
    ws2['A4'] = "Category"
    ws2['B4'] = "Count"
    ws2['C4'] = "Total"
    ws2['D4'] = "Average"
    for col in ['A', 'B', 'C', 'D']:
        ws2[f'{col}4'].font = header_font
        ws2[f'{col}4'].fill = header_fill
        ws2[f'{col}4'].alignment = Alignment(horizontal='center')
        ws2[f'{col}4'].border = border
    
    category_stats = Expense.objects.values('category').annotate(
        count=Count('id'),
        total=Sum('amount')
    ).order_by('-total')
    
    row = 5
    chart_start_row = row
    for stat in category_stats:
        cat_display = dict(Expense.CATEGORY_CHOICES).get(stat['category'], stat['category'])
        ws2[f'A{row}'] = cat_display
        ws2[f'B{row}'] = stat['count']
        ws2[f'C{row}'] = float(stat['total'])
        ws2[f'C{row}'].number_format = '"$"#,##0.00'
        ws2[f'D{row}'] = float(stat['total'] / stat['count'])
        ws2[f'D{row}'].number_format = '"$"#,##0.00'
        
        for col in ['A', 'B', 'C', 'D']:
            cell = ws2[f'{col}{row}']
            cell.border = border
            cell.alignment = Alignment(horizontal='center' if col in ['A', 'B'] else 'right')
        row += 1
    
    chart_end_row = row - 1

    # Pie Chart for Category Distribution
    if chart_end_row >= chart_start_row:
        pie = PieChart()
        labels = Reference(ws2, min_col=1, min_row=chart_start_row, max_row=chart_end_row)
        data = Reference(ws2, min_col=3, min_row=chart_start_row, max_row=chart_end_row)
        pie.add_data(data, titles_from_data=False)
        pie.set_categories(labels)
        pie.title = "Expenses by Category"
        pie.height = 12
        pie.width = 15
        ws2.add_chart(pie, "F3")

    # Payment Status Summary
    row += 2
    ws2[f'A{row}'] = "By Payment Status"
    ws2[f'A{row}'].font = subtitle_font
    
    row += 1
    status_row_start = row
    ws2[f'A{row}'] = "Status"
    ws2[f'B{row}'] = "Count"
    ws2[f'C{row}'] = "Total Amount"
    for col in ['A', 'B', 'C']:
        ws2[f'{col}{row}'].font = header_font
        ws2[f'{col}{row}'].fill = header_fill
        ws2[f'{col}{row}'].alignment = Alignment(horizontal='center')
        ws2[f'{col}{row}'].border = border
    
    status_stats = Expense.objects.values('payment_status').annotate(
        count=Count('id'),
        total=Sum('amount')
    ).order_by('-total')
    
    row += 1
    status_data_start = row
    for stat in status_stats:
        status_display = dict(Expense.STATUS_CHOICES).get(stat['payment_status'], stat['payment_status'])
        ws2[f'A{row}'] = status_display.upper()
        ws2[f'B{row}'] = stat['count']
        ws2[f'C{row}'] = float(stat['total'])
        ws2[f'C{row}'].number_format = '"$"#,##0.00'
        
        # Color coding
        if stat['payment_status'] == 'paid':
            ws2[f'A{row}'].fill =PatternFill(start_color="D1FAE5", end_color="D1FAE5", fill_type="solid")
        elif stat['payment_status'] == 'pending':
            ws2[f'A{row}'].fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
        
        for col in ['A', 'B', 'C']:
            ws2[f'{col}{row}'].border = border
            ws2[f'{col}{row}'].alignment = Alignment(horizontal='center' if col in ['A', 'B'] else 'right')
        row += 1
    
    # Status Bar Chart
    if row > status_data_start:
        bar = BarChart()
        bar.type = "col"
        bar.style = 10
        bar.title = "Amount by Payment Status"
        bar.y_axis.title = 'Amount ($)'
        
        data = Reference(ws2, min_col=3, min_row=status_row_start, max_row=row-1)
        cats = Reference(ws2, min_col=1, min_row=status_data_start, max_row=row-1)
        bar.add_data(data, titles_from_data=True)
        bar.set_categories(cats)
        bar.height = 10
        bar.width = 12
        ws2.add_chart(bar, "F20")

    # Column widths
    for col in ['A', 'B', 'C', 'D']:
        ws2.column_dimensions[col].width = 18

    # Generate response
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="Gado_Premier_Expenses_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
    wb.save(response)
    return response

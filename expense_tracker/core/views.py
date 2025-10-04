from django.db import IntegrityError, transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView, DeleteView, FormView
from django.core.files.storage import FileSystemStorage
from .forms import (
    SignUpForm, UserCreationForm, ExpenseForm, ExpenseApprovalForm,
    ApprovalRuleForm, ApprovalStepForm, ReceiptUploadForm
)
from .models import User, Company, Expense, ApprovalRule, Approval, ApprovalStep
from .currency import convert_currency
# from .ocr import process_receipt

class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = 'registration/signup.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        company = Company.objects.create(name=f"{form.cleaned_data['username']}'s Company")
        user = form.save(commit=False)
        user.is_staff = True
        user.is_superuser = True
        user.role = 'Admin'
        user.company = company
        user.set_password(form.cleaned_data['password'])
        user.save()
        return super().form_valid(form)

class UserListView(ListView):
    model = User
    template_name = 'user_list.html'
    context_object_name = 'users'

class UserCreateView(CreateView):
    model = User
    form_class = UserCreationForm
    template_name = 'user_form.html'
    success_url = reverse_lazy('user_list')

    def form_valid(self, form):
        user = form.save(commit=False)
        user.company = self.request.user.company
        user.set_password(form.cleaned_data['password'])
        user.save()
        return super().form_valid(form)

class UserUpdateView(UpdateView):
    model = User
    fields = ['username', 'email', 'first_name', 'last_name', 'role', 'manager']
    template_name = 'user_form.html'
    success_url = reverse_lazy('user_list')

class UserDeleteView(DeleteView):
    model = User
    template_name = 'user_confirm_delete.html'
    success_url = reverse_lazy('user_list')

# class ReceiptUploadView(FormView):
#     form_class = ReceiptUploadForm
#     template_name = 'receipt_upload.html'
#     success_url = reverse_lazy('expense_submit')

#     def form_valid(self, form):
#         receipt_file = self.request.FILES['receipt']
#         fs = FileSystemStorage()
#         filename = fs.save(receipt_file.name, receipt_file)

#         # Process the receipt and store data in the session
#         ocr_data = process_receipt(fs.path(filename))
#         self.request.session['ocr_data'] = ocr_data
#         self.request.session['receipt_path'] = filename

#         return super().form_valid(form)

class ExpenseCreateView(CreateView):
    model = Expense
    form_class = ExpenseForm
    template_name = 'expense_form.html'
    success_url = reverse_lazy('expense_history')

    # def get_initial(self):
    #     initial = super().get_initial()
    #     ocr_data = self.request.session.get('ocr_data')
    #     if ocr_data:
    #         initial['amount'] = ocr_data.get('amount')
    #         initial['date'] = ocr_data.get('date')
    #         initial['description'] = f"Scanned from receipt:\n\n{ocr_data.get('text')}"
    #     return initial

    def form_valid(self, form):
        expense = form.save(commit=False)
        expense.user = self.request.user
        expense.company = self.request.user.company

        # # Attach the receipt if it exists in the session
        # receipt_path = self.request.session.get('receipt_path')
        # if receipt_path:
        #     expense.receipt.name = receipt_path
        #     # Clear session data
        #     del self.request.session['ocr_data']
        #     del self.request.session['receipt_path']

        approval_rule = ApprovalRule.objects.filter(company=self.request.user.company).first()
        if not approval_rule:
            expense.save()
            return super().form_valid(form)

        expense.approval_rule = approval_rule
        expense.save()

        for step in approval_rule.steps.all():
            Approval.objects.create(
                expense=expense,
                approver=step.approver,
                sequence=step.sequence,
                status='Waiting' if step.sequence > 1 else 'Pending'
            )
        return super().form_valid(form)

class ExpenseHistoryView(ListView):
    model = Expense
    template_name = 'expense_history.html'
    context_object_name = 'expenses'

    def get_queryset(self):
        return Expense.objects.filter(user=self.request.user)

class ApprovalDashboardView(ListView):
    model = Approval
    template_name = 'approval_dashboard.html'
    context_object_name = 'approvals'

    def get_queryset(self):
        return Approval.objects.filter(approver=self.request.user, status='Pending')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        approvals_with_converted_amounts = []

        manager_currency = self.request.user.company.currency

        for approval in context['approvals']:
            expense = approval.expense
            converted_amount = convert_currency(
                expense.amount,
                expense.currency,
                manager_currency
            )
            approvals_with_converted_amounts.append({
                'approval': approval,
                'converted_amount': converted_amount,
                'manager_currency': manager_currency
            })

        context['approvals_with_converted_amounts'] = approvals_with_converted_amounts
        return context

class ProcessApprovalView(FormView):
    form_class = ExpenseApprovalForm
    template_name = 'expense_reject_form.html'
    success_url = reverse_lazy('approval_dashboard')

    def dispatch(self, request, *args, **kwargs):
        self.action = kwargs.get('action')
        if self.action == 'approve':
            return self.approve_expense()
        return super().dispatch(request, *args, **kwargs)

    def approve_expense(self):
        with transaction.atomic():
            approval = get_object_or_404(Approval, pk=self.kwargs['pk'], approver=self.request.user)
            self._process_approval(approval, 'Approved')
        return redirect(self.get_success_url())

    def form_valid(self, form):
        with transaction.atomic():
            approval = get_object_or_404(Approval, pk=self.kwargs['pk'], approver=self.request.user)
            comments = form.cleaned_data.get('comments')
            self._process_approval(approval, 'Rejected', comments)
        return super().form_valid(form)

    def _process_approval(self, approval, status, comments=None):
        approval.status = status
        if comments:
            approval.comments = comments
        approval.save()

        expense = approval.expense
        if status == 'Rejected':
            expense.status = 'Rejected'
            if comments:
                expense.comments = comments
            expense.save()
            expense.approvals.filter(status__in=['Pending', 'Waiting']).delete()
            return

        if self._check_for_final_approval(expense, approval):
            expense.status = 'Approved'
            expense.save()
            expense.approvals.filter(status__in=['Pending', 'Waiting']).delete()
        elif expense.approval_rule.rule_type == 'Sequenced':
            next_approval = expense.approvals.filter(sequence=approval.sequence + 1).first()
            if next_approval:
                next_approval.status = 'Pending'
                next_approval.save()

    def _check_for_final_approval(self, expense, current_approval):
        rule = expense.approval_rule
        if not rule:
            return False

        is_approved = False

        if rule.rule_type in ['Specific', 'Hybrid'] and rule.specific_approver:
            if current_approval.approver == rule.specific_approver and current_approval.status == 'Approved':
                is_approved = True

        if not is_approved and rule.rule_type in ['Percentage', 'Hybrid'] and rule.percentage_threshold:
            total_approvers = expense.approvals.count()
            if total_approvers > 0:
                approved_count = expense.approvals.filter(status='Approved').count()
                percentage = (approved_count / total_approvers) * 100
                if percentage >= rule.percentage_threshold:
                    is_approved = True

        if not is_approved and rule.rule_type == 'Sequenced':
            last_approval_in_chain = expense.approvals.order_by('-sequence').first()
            if current_approval == last_approval_in_chain and current_approval.status == 'Approved':
                is_approved = True

        all_votes_in = not expense.approvals.filter(status__in=['Pending', 'Waiting']).exists()
        if all_votes_in and not is_approved:
            expense.status = 'Rejected'
            expense.save()

        return is_approved

class ApprovalRuleUpdateView(UpdateView):
    model = ApprovalRule
    form_class = ApprovalRuleForm
    template_name = 'approval_rule_form.html'
    success_url = reverse_lazy('approval_rule_update')

    def get_object(self, queryset=None):
        rule, created = ApprovalRule.objects.get_or_create(company=self.request.user.company)
        return rule

class ManageApprovalStepsView(FormView):
    form_class = ApprovalStepForm
    template_name = 'manage_approval_steps.html'

    def get_success_url(self):
        return reverse_lazy('manage_approval_steps', kwargs={'rule_pk': self.kwargs['rule_pk']})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        rule = get_object_or_404(ApprovalRule, pk=self.kwargs['rule_pk'])
        context['rule'] = rule
        context['steps'] = rule.steps.all()
        return context

    def form_valid(self, form):
        rule = get_ot_object_or_404(ApprovalRule, pk=self.kwargs['rule_pk'])
        step = form.save(commit=False)
        step.rule = rule
        try:
            step.save()
        except IntegrityError:
            form.add_error('sequence', 'A step with this sequence number already exists.')
            return self.form_invalid(form)
        return super().form_valid(form)

class ApprovalStepDeleteView(DeleteView):
    model = ApprovalStep
    template_name = 'approval_step_confirm_delete.html'

    def get_success_url(self):
        return reverse_lazy('manage_approval_steps', kwargs={'rule_pk': self.object.rule.pk})
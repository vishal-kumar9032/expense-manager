from django import forms
from .models import User, Expense, ApprovalRule

class SignUpForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'password', 'email', 'first_name', 'last_name']
        widgets = {
            'password': forms.PasswordInput(),
        }

class UserCreationForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'password', 'email', 'first_name', 'last_name', 'role', 'manager']
        widgets = {
            'password': forms.PasswordInput(),
        }

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['amount', 'currency', 'category', 'description', 'date']

class ExpenseApprovalForm(forms.Form):
    comments = forms.CharField(widget=forms.Textarea, required=True)

from .models import ApprovalStep

class ApprovalRuleForm(forms.ModelForm):
    class Meta:
        model = ApprovalRule
        fields = ['name', 'rule_type', 'percentage_threshold', 'specific_approver']

class ApprovalStepForm(forms.ModelForm):
    class Meta:
        model = ApprovalStep
        fields = ['approver', 'sequence']

class ReceiptUploadForm(forms.Form):
    receipt = forms.ImageField()
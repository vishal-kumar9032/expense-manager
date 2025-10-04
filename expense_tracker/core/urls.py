from django.urls import path
from .views import (
    SignUpView, UserListView, UserCreateView, UserUpdateView, UserDeleteView,
    ExpenseCreateView, ExpenseHistoryView, ApprovalDashboardView,
    ProcessApprovalView, ApprovalRuleUpdateView,
    ManageApprovalStepsView, ApprovalStepDeleteView, ReceiptUploadView
)

urlpatterns = [
    path('signup/', SignUpView.as_view(), name='signup'),
    path('users/', UserListView.as_view(), name='user_list'),
    path('users/create/', UserCreateView.as_view(), name='user_create'),
    path('users/<int:pk>/update/', UserUpdateView.as_view(), name='user_update'),
    path('users/<int:pk>/delete/', UserDeleteView.as_view(), name='user_delete'),
    path('expenses/submit/', ExpenseCreateView.as_view(), name='expense_submit'),
    # path('expenses/upload-receipt/', ReceiptUploadView.as_view(), name='receipt_upload'),
    path('expenses/history/', ExpenseHistoryView.as_view(), name='expense_history'),
    path('approvals/', ApprovalDashboardView.as_view(), name='approval_dashboard'),
    path('approvals/<int:pk>/<str:action>/', ProcessApprovalView.as_view(), name='process_approval'),
    path('settings/approval-rule/', ApprovalRuleUpdateView.as_view(), name='approval_rule_update'),
    path('settings/approval-rule/<int:rule_pk>/steps/', ManageApprovalStepsView.as_view(), name='manage_approval_steps'),
    path('settings/approval-step/<int:pk>/delete/', ApprovalStepDeleteView.as_view(), name='approval_step_delete'),
]
from django.test import TestCase, Client
from django.urls import reverse
from .models import User, Company, Expense, ApprovalRule, ApprovalStep, Approval
from decimal import Decimal

class CoreTestCase(TestCase):
    def setUp(self):
        # Create a company and an admin user for the company
        self.company = Company.objects.create(name="Test Corp", currency="USD")
        self.admin = User.objects.create_user(username="admin", password="password", company=self.company, role="Admin")

        # Create a manager and an employee
        self.manager = User.objects.create_user(username="manager", password="password", company=self.company, role="Manager")
        self.employee = User.objects.create_user(username="employee", password="password", company=self.company, role="Employee", manager=self.manager)

        self.client = Client()

    def test_company_creation(self):
        self.assertEqual(Company.objects.count(), 1)
        self.assertEqual(self.company.name, "Test Corp")

    def test_user_creation(self):
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(self.employee.manager, self.manager)

    def test_signup_creates_company_and_admin(self):
        client = Client()
        response = client.post(reverse('signup'), {
            'username': 'newadmin',
            'password': 'password',
            'email': 'newadmin@test.com',
            'first_name': 'New',
            'last_name': 'Admin'
        })
        self.assertEqual(response.status_code, 302) # Redirects on success
        self.assertEqual(Company.objects.count(), 2)
        self.assertTrue(User.objects.filter(username='newadmin', role='Admin').exists())

    def test_expense_submission(self):
        self.client.login(username="employee", password="password")
        response = self.client.post(reverse('expense_submit'), {
            'amount': '100.00',
            'currency': 'USD',
            'category': 'Travel',
            'description': 'Test expense',
            'date': '2024-01-01'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Expense.objects.filter(user=self.employee, amount=Decimal('100.00')).exists())

    def test_sequenced_approval_workflow(self):
        # Setup a simple approval rule
        rule = ApprovalRule.objects.create(company=self.company, name="Manager Approval")
        ApprovalStep.objects.create(rule=rule, approver=self.manager, sequence=1)

        # Employee submits an expense
        self.client.login(username="employee", password="password")
        self.client.post(reverse('expense_submit'), {
            'amount': '250.00',
            'currency': 'USD',
            'category': 'Meals',
            'description': 'Client lunch',
            'date': '2024-01-02'
        })

        expense = Expense.objects.get(amount=Decimal('250.00'))
        self.assertEqual(expense.status, 'Pending')

        # Check that an approval object was created for the manager
        approval = Approval.objects.get(expense=expense)
        self.assertEqual(approval.approver, self.manager)
        self.assertEqual(approval.status, 'Pending')

        # Manager approves the expense
        self.client.login(username="manager", password="password")
        self.client.get(reverse('process_approval', kwargs={'pk': approval.pk, 'action': 'approve'}))

        # Verify the expense is now approved
        expense.refresh_from_db()
        self.assertEqual(expense.status, 'Approved')

        # Verify the approval object was processed
        approval.refresh_from_db()
        self.assertEqual(approval.status, 'Approved')

    def test_expense_rejection(self):
        rule = ApprovalRule.objects.create(company=self.company, name="Rejection Rule")
        ApprovalStep.objects.create(rule=rule, approver=self.manager, sequence=1)

        self.client.login(username="employee", password="password")
        self.client.post(reverse('expense_submit'), {
            'amount': '50.00',
            'currency': 'USD',
            'category': 'Office Supplies',
            'description': 'New stapler',
            'date': '2024-01-03'
        })

        expense = Expense.objects.get(amount=Decimal('50.00'))
        approval = Approval.objects.get(expense=expense)

        self.client.login(username="manager", password="password")
        self.client.post(reverse('process_approval', kwargs={'pk': approval.pk, 'action': 'reject'}), {
            'comments': 'Not a valid expense'
        })

        expense.refresh_from_db()
        self.assertEqual(expense.status, 'Rejected')
        self.assertEqual(expense.comments, 'Not a valid expense')

        approval.refresh_from_db()
        self.assertEqual(approval.status, 'Rejected')
        self.assertEqual(approval.comments, 'Not a valid expense')
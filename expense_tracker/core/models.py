from django.contrib.auth.models import AbstractUser
from django.db import models

class Company(models.Model):
    name = models.CharField(max_length=255)
    currency = models.CharField(max_length=3, default='USD')

    def __str__(self):
        return self.name

class User(AbstractUser):
    ROLE_CHOICES = (
        ('Admin', 'Admin'),
        ('Manager', 'Manager'),
        ('Employee', 'Employee'),
    )
    company = models.ForeignKey(Company, on_delete=models.CASCADE, null=True, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    manager = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')

class ApprovalRule(models.Model):
    RULE_CHOICES = (
        ('Sequenced', 'Sequenced'),
        ('Percentage', 'Percentage'),
        ('Specific', 'Specific Approver'),
        ('Hybrid', 'Hybrid'),
    )
    company = models.OneToOneField(Company, on_delete=models.CASCADE)
    name = models.CharField(max_length=255, default="Default Approval Flow")
    rule_type = models.CharField(max_length=10, choices=RULE_CHOICES, default='Sequenced')
    percentage_threshold = models.PositiveIntegerField(null=True, blank=True, help_text="e.g., 60 for 60%")
    specific_approver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='rule_specific_approver')

    def __str__(self):
        return self.name

class ApprovalStep(models.Model):
    rule = models.ForeignKey(ApprovalRule, on_delete=models.CASCADE, related_name='steps')
    approver = models.ForeignKey(User, on_delete=models.CASCADE)
    sequence = models.PositiveIntegerField()

    class Meta:
        ordering = ['sequence']
        unique_together = ('rule', 'sequence')

class Expense(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    approval_rule = models.ForeignKey(ApprovalRule, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3)
    category = models.CharField(max_length=255)
    description = models.TextField()
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    comments = models.TextField(blank=True, null=True)
    receipt = models.ImageField(upload_to='receipts/', blank=True, null=True)

    def __str__(self):
        return f'{self.user.username} - {self.amount} {self.currency}'

class Approval(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Waiting', 'Waiting'),
    )
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name='approvals')
    approver = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Waiting')
    sequence = models.PositiveIntegerField()
    comments = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['sequence']
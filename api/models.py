import random
import string
from django.db import models
from django.contrib.auth.models import User

def generate_join_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

class Trip(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, null=True, related_name='owned_trips')
    collaborators = models.ManyToManyField(User, related_name='joined_trips', blank=True)
    name = models.CharField(max_length=100)
    join_code = models.CharField(max_length=6, unique=True, default=generate_join_code)
    created_at = models.DateTimeField(auto_now_add=True)

class Participant(models.Model):
    trip = models.ForeignKey(Trip, related_name='participants', on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    upi_id = models.CharField(max_length=100, blank=True, null=True)

class Expense(models.Model):
    trip = models.ForeignKey(Trip, related_name='expenses', on_delete=models.CASCADE)
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_by = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name='paid_expenses')
    split_among = models.ManyToManyField(Participant, related_name='shared_expenses', blank=True)
    date = models.DateTimeField(auto_now_add=True)
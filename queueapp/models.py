from django.db import models


class Patient(models.Model):
    STATUS_CHOICES = [
        ('waiting', 'Waiting'),
        ('serving', 'Serving'),
        ('completed', 'Completed'),
    ]

    name = models.CharField(max_length=200)
    token_number = models.IntegerField(unique=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='waiting'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Token {self.token_number} - {self.name}"


class ClinicSettings(models.Model):
    average_consultation_time = models.IntegerField(default=10)

    def __str__(self):
        return f"Avg Consultation Time: {self.average_consultation_time} mins"

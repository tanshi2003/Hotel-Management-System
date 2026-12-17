import uuid

from django.conf import settings
from django.db import models


class Conversation(models.Model):
    """A guest-owned conversation with the hotel's travel concierge."""
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='travel_conversations')
    title = models.CharField(max_length=120, default='New travel plan')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-updated_at',)

    def __str__(self):
        return f'{self.title} ({self.user_id})'


class ChatMessage(models.Model):
    class Role(models.TextChoices):
        USER = 'user', 'User'
        ASSISTANT = 'assistant', 'Assistant'

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=12, choices=Role.choices)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('created_at', 'pk')
        indexes = [models.Index(fields=('conversation', 'created_at'))]

    def __str__(self):
        return f'{self.role}: {self.content[:48]}'


class TravelItinerary(models.Model):
    """Structured plan returned by the assistant; dates and budget remain user supplied."""
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='itineraries')
    destination = models.CharField(max_length=120)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    travelers = models.PositiveSmallIntegerField(default=1)
    budget_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    budget_currency = models.CharField(max_length=3, default='INR')
    interests = models.JSONField(default=list, blank=True)
    plan = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.destination} itinerary'

from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import OfficerProfile


@receiver(post_save, sender=User)
def create_officer_profile(sender, instance, created, **kwargs):
    if created:
        OfficerProfile.objects.get_or_create(user=instance)

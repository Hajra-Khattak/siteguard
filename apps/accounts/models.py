"""
accounts/models.py
──────────────────
Extends Django's built-in User with a role field.
Roles control which views and nav items are available.
"""
from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """
    One-to-one extension of the built-in User model.
    Created automatically via the post_save signal below.
    """

    ROLE_OWNER = "owner"
    ROLE_PM = "pm"
    ROLE_STOREKEEPER = "store"

    ROLES = [
        (ROLE_OWNER, "Owner"),
        (ROLE_PM, "Project Manager"),
        (ROLE_STOREKEEPER, "Storekeeper"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=10, choices=ROLES, default=ROLE_PM)
    phone = models.CharField(max_length=30, blank=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

    # ── Convenience helpers ──────────────────────────────────────────────────

    @property
    def is_owner(self):
        return self.role == self.ROLE_OWNER

    @property
    def is_pm(self):
        return self.role == self.ROLE_PM

    @property
    def is_storekeeper(self):
        return self.role == self.ROLE_STOREKEEPER

    @property
    def can_view_reports(self):
        """Owners and PMs can view reports; storekeepers only enter data."""
        return self.role in (self.ROLE_OWNER, self.ROLE_PM)


# ── Signal: auto-create UserProfile when a User is created ──────────────────

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, "profile"):
        instance.profile.save()

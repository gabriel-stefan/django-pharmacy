from django.contrib.auth.signals import user_login_failed
from django.dispatch import receiver
from django.core.mail import mail_admins
from django.core.cache import cache

from django.db.models.signals import m2m_changed
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from .models import CustomUser

@receiver(user_login_failed)
def login_failed_handler(sender, credentials, request, **kwargs):
    username = credentials.get("username", "")
    ip = request.META.get("REMOTE_ADDR") if request else "unknown"
    key = f"failed:{username}:{ip}"
    count = cache.get(key, 0) + 1
    cache.set(key, count, 120) 

    if count >= 3:
        subject = "Logari suspecte"
        text_message = f"Logari suspecte pentru user {username} de la IP {ip}"
        html_message = f"""
        <html>
          <body>
            <div style="background-color:red; padding:10px;">
              <h1 style="color:white;">Logari suspecte</h1>
              <p style="color:white;">User: {username}</p>
              <p style="color:white;">IP: {ip}</p>
            </div>
          </body>
        </html>
        """
        mail_admins(subject, text_message, html_message=html_message, fail_silently=False)


@receiver(m2m_changed, sender=CustomUser.groups.through)  #da permisiune de staff la toti userii care sunt adaugati ca și moderatori
def make_moderator_staff(sender, instance, action, pk_set, **kwargs):
    if action in ['post_add', 'post_remove', 'post_clear']:
        moderators_group = Group.objects.get(name='Moderatori')
        if moderators_group in instance.groups.all():
            instance.is_staff = True
        else:
            instance.is_staff = False
        instance.save()
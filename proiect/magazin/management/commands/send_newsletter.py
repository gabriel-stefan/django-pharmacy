from django.core.management.base import BaseCommand
from django.utils import timezone
from django.core.mail import send_mail
from magazin.models import CustomUser
from datetime import timedelta

class Command(BaseCommand):
    help = "Trimite newsletter utilizatorilor mai vechi de X minute și care sunt abonați"

    def handle(self, *args, **kwargs):
        X_minutes = 30
        now = timezone.now()

        users = CustomUser.objects.filter(
            newsletter_subscribed=True,
        )

        for user in users:
            try:
                send_mail(
                    subject="Newsletter saptamanal",
                    message="Salut! Iată ultimele noutăți din magazin.",
                    from_email="gabrielstefan04@gmail.com",
                    recipient_list=[user.email],
                    fail_silently=False
                )
                self.stdout.write(f"Newsletter trimis către {user.email}")
            except Exception as e:
                self.stderr.write(f"Eroare trimitere newsletter către {user.email}: {e}")

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
from datetime import date
from magazin.models import Product
import os

CustomUser = get_user_model()

class Command(BaseCommand):
    help = 'Trimite raport zilnic adminilor'

    def handle(self, *args, **kwargs):
        today = date.today()
        
        new_users_count = CustomUser.objects.filter(date_joined__date=today).count()

        new_products_count = Product.objects.filter(created_at__date=today).count()

        subject = f"Raport zilnic site - {today}"
        message = f"""
Raport zilnic pentru data: {today}

Utilizatori noi: {new_users_count}
Produse adaugate: {new_products_count}
        """
        admin_emails = [email for name, email in settings.ADMINS]
        if admin_emails:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=admin_emails,
            )
            self.stdout.write(self.style.SUCCESS(f"Raport trimis către: {', '.join(admin_emails)}"))
        else:
            self.stdout.write(self.style.WARNING("Nu sunt admini definiți în settings.ADMINS"))

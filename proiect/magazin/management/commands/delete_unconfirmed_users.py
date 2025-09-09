from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from magazin.models import CustomUser

class Command(BaseCommand):
    help = 'Sterge utilizatorii inregistrati dar neconfirmati dupa K minute'

    def handle(self, *args, **options):
        K = 2 
        threshold = timezone.now() - timedelta(minutes=K)
        users_to_delete = CustomUser.objects.filter(email_confirmat=False, is_superuser=False, date_joined__lt=threshold)
        count = users_to_delete.count()
        users_to_delete.delete()
        self.stdout.write(self.style.SUCCESS(f"{count} utilizatori neconfirmati stersi"))

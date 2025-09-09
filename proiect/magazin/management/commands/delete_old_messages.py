# magazin/management/commands/delete_old_messages.py

from django.core.management.base import BaseCommand
from django.conf import settings
import os
import time

class Command(BaseCommand):
    help = "Sterge fisierele JSON de contact mai vechi de X zile"

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,  
            help='Numarul de zile după care mesajele vechi sunt sterse'
        )

    def handle(self, *args, **options):
        days = options['days']
        cutoff_time = time.time() - (days * 86400)  

        messages_folder = os.path.join(settings.BASE_DIR, 'magazin', 'mesaje')
        if not os.path.exists(messages_folder):
            self.stdout.write(self.style.WARNING(f"Folderul {messages_folder} nu există"))
            return

        deleted_files = 0
        for filename in os.listdir(messages_folder):
            if filename.endswith('.json'):
                filepath = os.path.join(messages_folder, filename)
                if os.path.getmtime(filepath) < cutoff_time:
                    os.remove(filepath)
                    deleted_files += 1
                    self.stdout.write(f"Șters: {filename}")

        self.stdout.write(self.style.SUCCESS(f"Total fișiere șterse: {deleted_files}"))

from django.core.management.base import BaseCommand
from loadapp.utils import check_and_notify_overdue

class Command(BaseCommand):
    help = 'Checks for overdue loan transactions and notifies customers'

    def handle(self, *args, **options):
        self.stdout.write('Checking for overdue loads...')
        count = check_and_notify_overdue()
        self.stdout.write(self.style.SUCCESS(f'Successfully updated and notified {count} overdue transactions.'))

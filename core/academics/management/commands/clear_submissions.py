from django.core.management.base import BaseCommand
from academics.models import MarkSubmission

class Command(BaseCommand):
    help = 'Clear all MarkSubmission records to start fresh'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('This will delete ALL MarkSubmission records!'))
        
        # Count existing submissions
        count = MarkSubmission.objects.count()
        self.stdout.write(f'Found {count} existing submissions')
        
        # Delete all submissions
        MarkSubmission.objects.all().delete()
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully deleted {count} MarkSubmission records')
        )
        self.stdout.write(
            self.style.SUCCESS('Teachers can now submit marks fresh and buttons should be enabled')
        )

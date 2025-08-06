from django.core.management.base import BaseCommand
from academics.models import User, Subject

class Command(BaseCommand):
    help = 'Fix teacher-subject associations to ensure all teachers can submit marks'

    def handle(self, *args, **options):
        teachers = User.objects.filter(role='teacher')
        subjects = Subject.objects.all()
        
        self.stdout.write(f"Found {teachers.count()} teachers and {subjects.count()} subjects")
        
        for teacher in teachers:
            # Get current subjects taught
            current_subjects = list(teacher.subjects_taught.all())
            
            if not current_subjects:
                # If teacher has no subjects, assign all subjects
                teacher.subjects_taught.set(subjects)
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Assigned all subjects to teacher: {teacher.name} ({teacher.email})'
                    )
                )
            else:
                self.stdout.write(
                    f'Teacher {teacher.name} already has subjects: {[s.name for s in current_subjects]}'
                )
        
        self.stdout.write(self.style.SUCCESS('Teacher-subject associations fixed successfully!'))

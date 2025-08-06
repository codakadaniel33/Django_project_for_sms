from django.core.management.base import BaseCommand
from django.utils import timezone
from academics.models import MarkSubmission, User, Subject, ExamType, AcademicYear

class Command(BaseCommand):
    help = 'Test creating a mark submission directly'

    def handle(self, *args, **options):
        try:
            # Get a teacher
            teacher = User.objects.filter(role='teacher').first()
            if not teacher:
                self.stdout.write(self.style.ERROR("No teachers found!"))
                return
            
            # Get a subject
            subject = Subject.objects.first()
            if not subject:
                self.stdout.write(self.style.ERROR("No subjects found!"))
                return
            
            # Get an exam type
            exam_type = ExamType.objects.first()
            if not exam_type:
                self.stdout.write(self.style.ERROR("No exam types found!"))
                return
            
            # Get academic year
            academic_year = AcademicYear.objects.filter(is_current=True).first()
            if not academic_year:
                academic_year = AcademicYear.objects.first()
            if not academic_year:
                self.stdout.write(self.style.ERROR("No academic years found!"))
                return
            
            self.stdout.write(f"Testing with:")
            self.stdout.write(f"  Teacher: {teacher.name} ({teacher.email})")
            self.stdout.write(f"  Subject: {subject.name}")
            self.stdout.write(f"  Exam Type: {exam_type.name}")
            self.stdout.write(f"  Academic Year: {academic_year.year}")
            
            # Try to create a test submission
            submission, created = MarkSubmission.objects.update_or_create(
                teacher=teacher,
                subject=subject,
                exam_type=exam_type,
                student_class="Test Class",
                academic_year=academic_year,
                defaults={
                    'submitted_at': timezone.now(),
                    'is_approved': False,
                    'can_resubmit': False,
                }
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS(f"✓ Test submission created successfully! ID: {submission.id}"))
            else:
                self.stdout.write(self.style.WARNING(f"Test submission already existed, updated. ID: {submission.id}"))
            
            # Verify it exists
            verify = MarkSubmission.objects.filter(id=submission.id).first()
            if verify:
                self.stdout.write(self.style.SUCCESS("✓ Submission verified in database"))
                self.stdout.write(f"  Submitted at: {verify.submitted_at}")
            else:
                self.stdout.write(self.style.ERROR("✗ Submission not found in database!"))
            
            # Show total count
            total = MarkSubmission.objects.count()
            self.stdout.write(f"Total submissions in database: {total}")
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error: {str(e)}"))
            import traceback
            self.stdout.write(traceback.format_exc())

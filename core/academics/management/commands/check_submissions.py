from django.core.management.base import BaseCommand
from academics.models import MarkSubmission, User, Subject, ExamType, AcademicYear

class Command(BaseCommand):
    help = 'Check current state of mark submissions in the database'

    def handle(self, *args, **options):
        self.stdout.write("=== MARK SUBMISSIONS DEBUG ===")
        
        # Check total submissions
        total_submissions = MarkSubmission.objects.count()
        self.stdout.write(f"Total submissions in database: {total_submissions}")
        
        if total_submissions == 0:
            self.stdout.write(self.style.WARNING("No submissions found in database!"))
            return
        
        # Show recent submissions
        self.stdout.write("\n=== RECENT SUBMISSIONS ===")
        recent_submissions = MarkSubmission.objects.all().order_by('-submitted_at')[:10]
        
        for i, sub in enumerate(recent_submissions, 1):
            self.stdout.write(f"{i}. ID: {sub.id}")
            self.stdout.write(f"   Teacher: {sub.teacher.name} ({sub.teacher.email})")
            self.stdout.write(f"   Subject: {sub.subject.name}")
            self.stdout.write(f"   Exam Type: {sub.exam_type.name}")
            self.stdout.write(f"   Class: {sub.student_class}")
            self.stdout.write(f"   Academic Year: {sub.academic_year.year}")
            self.stdout.write(f"   Submitted: {sub.submitted_at}")
            self.stdout.write(f"   Approved: {sub.is_approved}")
            self.stdout.write("   ---")
        
        # Check academic years
        self.stdout.write("\n=== ACADEMIC YEARS ===")
        academic_years = AcademicYear.objects.all().order_by('-year')
        for ay in academic_years:
            submission_count = MarkSubmission.objects.filter(academic_year=ay).count()
            current_marker = " (CURRENT)" if ay.is_current else ""
            self.stdout.write(f"{ay.year}: {submission_count} submissions{current_marker}")
        
        # Check teachers
        self.stdout.write("\n=== TEACHERS WITH SUBMISSIONS ===")
        teachers_with_submissions = User.objects.filter(
            role='teacher',
            mark_submissions__isnull=False
        ).distinct()
        
        for teacher in teachers_with_submissions:
            submission_count = teacher.mark_submissions.count()
            self.stdout.write(f"{teacher.name} ({teacher.email}): {submission_count} submissions")
        
        self.stdout.write(self.style.SUCCESS("\nDebug check completed!"))

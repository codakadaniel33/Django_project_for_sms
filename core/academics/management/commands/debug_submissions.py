from django.core.management.base import BaseCommand
from academics.models import MarkSubmission, Marks, AcademicYear, User

class Command(BaseCommand):
    help = 'Debug submissions and marks data'

    def handle(self, *args, **options):
        self.stdout.write("=== DEBUG SUBMISSIONS AND MARKS ===")
        
        # Check academic years
        academic_years = AcademicYear.objects.all()
        self.stdout.write(f"\nAcademic Years ({academic_years.count()}):")
        for year in academic_years:
            self.stdout.write(f"  - {year.year} (Current: {year.is_current})")
        
        current_year = AcademicYear.objects.filter(is_current=True).first()
        self.stdout.write(f"\nCurrent Academic Year: {current_year.year if current_year else 'None'}")
        
        # Check all submissions
        all_submissions = MarkSubmission.objects.all()
        self.stdout.write(f"\nTotal MarkSubmissions: {all_submissions.count()}")
        
        for submission in all_submissions:
            self.stdout.write(f"  - ID: {submission.id}")
            self.stdout.write(f"    Teacher: {submission.teacher.name} ({submission.teacher.email})")
            self.stdout.write(f"    Subject: {submission.subject.name}")
            self.stdout.write(f"    Exam Type: {submission.exam_type.name}")
            self.stdout.write(f"    Class: {submission.student_class}")
            self.stdout.write(f"    Academic Year: {submission.academic_year.year}")
            self.stdout.write(f"    Submitted: {submission.submitted_at}")
            self.stdout.write(f"    Approved: {submission.is_approved}")
            self.stdout.write(f"    Can Resubmit: {submission.can_resubmit}")
            self.stdout.write("")
        
        # Check marks for each submission
        for submission in all_submissions:
            marks = Marks.objects.filter(
                teacher=submission.teacher,
                subject=submission.subject,
                exam_type=submission.exam_type,
                academic_year=submission.academic_year
            )
            self.stdout.write(f"Marks for submission {submission.id}: {marks.count()} records")
            for mark in marks[:3]:  # Show first 3
                self.stdout.write(f"  - {mark.student.name}: {mark.marks_obtained}/{mark.total_marks} ({mark.grade})")
            if marks.count() > 3:
                self.stdout.write(f"  ... and {marks.count() - 3} more")
            self.stdout.write("")
        
        # Check teachers
        teachers = User.objects.filter(role='teacher')
        self.stdout.write(f"\nTeachers ({teachers.count()}):")
        for teacher in teachers:
            self.stdout.write(f"  - {teacher.name} ({teacher.email})")
            subjects = teacher.subjects_taught.all()
            self.stdout.write(f"    Subjects: {', '.join([s.name for s in subjects])}")
        
        self.stdout.write("\n=== END DEBUG ===")

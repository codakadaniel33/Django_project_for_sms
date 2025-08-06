from django.core.management.base import BaseCommand
from academics.models import MarkSubmission, Marks, User

class Command(BaseCommand):
    help = 'Fix existing MarkSubmission records and Marks with missing teacher information and incorrect approval status'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting to fix MarkSubmission records and Marks...'))
        
        # First, let's fix marks with missing teachers
        marks_without_teacher = Marks.objects.filter(teacher__isnull=True)
        self.stdout.write(f'Found {marks_without_teacher.count()} marks without teacher')
        
        # Get a default teacher (first teacher user)
        default_teacher = User.objects.filter(role='teacher').first()
        if default_teacher:
            marks_without_teacher.update(teacher=default_teacher)
            self.stdout.write(f'Assigned default teacher {default_teacher.name} to marks without teacher')
        
        # Also fix marks with teachers that have empty names
        marks_with_empty_teacher_names = Marks.objects.filter(teacher__name='')
        self.stdout.write(f'Found {marks_with_empty_teacher_names.count()} marks with teachers having empty names')
        
        # Update teacher names from email if name is empty
        for mark in marks_with_empty_teacher_names:
            if mark.teacher and not mark.teacher.name and mark.teacher.email:
                mark.teacher.name = mark.teacher.email.split('@')[0].title()
                mark.teacher.save()
                self.stdout.write(f'Updated teacher name to {mark.teacher.name}')
        
        # Now fix submissions
        submissions = MarkSubmission.objects.all()
        fixed_count = 0
        deleted_count = 0
        
        for submission in submissions:
            # Check if submission has a valid teacher
            if not submission.teacher or not submission.teacher.name:
                self.stdout.write(f'Found submission with invalid teacher: {submission}')
                
                # Try to find the correct teacher from the marks
                marks = Marks.objects.filter(
                    subject=submission.subject,
                    exam_type=submission.exam_type,
                    academic_year=submission.academic_year
                ).exclude(teacher__isnull=True).first()
                
                if marks and marks.teacher:
                    # Update the submission with the correct teacher
                    submission.teacher = marks.teacher
                    submission.is_approved = False  # Reset approval status
                    submission.approved_by = None
                    submission.approved_at = None
                    submission.can_resubmit = False
                    submission.save()
                    self.stdout.write(f'Fixed submission: assigned teacher {marks.teacher.name}')
                    fixed_count += 1
                elif default_teacher:
                    # Assign default teacher
                    submission.teacher = default_teacher
                    submission.is_approved = False
                    submission.approved_by = None
                    submission.approved_at = None
                    submission.can_resubmit = False
                    submission.save()
                    self.stdout.write(f'Fixed submission: assigned default teacher {default_teacher.name}')
                    fixed_count += 1
                else:
                    # No valid teacher found, delete the submission
                    self.stdout.write(f'No valid teacher found for submission {submission}, deleting...')
                    submission.delete()
                    deleted_count += 1
            else:
                # Submission has valid teacher, but check if it's incorrectly approved
                if submission.is_approved and not submission.approved_by:
                    submission.is_approved = False
                    submission.approved_at = None
                    submission.can_resubmit = False
                    submission.save()
                    self.stdout.write(f'Reset approval status for submission: {submission}')
                    fixed_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully fixed {fixed_count} submissions and deleted {deleted_count} invalid submissions'
            )
        )

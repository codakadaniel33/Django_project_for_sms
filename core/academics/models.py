from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class User(AbstractUser):
    ROLE_CHOICES = (
        ('teacher', 'Teacher'),
        ('staff', 'Staff'),
    )
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=255, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    profile_picture = models.ImageField(upload_to='profile_pictures/', null=True, blank=True)
    subjects_taught = models.ManyToManyField('Subject', blank=True, related_name='teachers')
    classes_assigned = models.CharField(max_length=255, blank=True, help_text='Comma-separated list of classes, e.g., Form 1,Form 2')


    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.name or self.email

class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name



class Student(models.Model):
    name = models.CharField(max_length=200)
    admission_number = models.CharField(max_length=50, unique=True)
    CLASS_CHOICES = (
        ('Form 1', 'Form 1'),
        ('Form 2', 'Form 2'),
        ('Form 3', 'Form 3'),
        ('Form 4', 'Form 4'),
    )
    student_class = models.CharField(max_length=10, choices=CLASS_CHOICES)

    def get_full_name(self):
        return self.name

    def __str__(self):
        return f"{self.get_full_name()} ({self.admission_number})"

class AcademicYear(models.Model):
    year = models.CharField(max_length=20, unique=True, help_text='e.g., 2023-2024')
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False, help_text='Mark as current academic year')
    
    class Meta:
        ordering = ['-start_date']
    
    def save(self, *args, **kwargs):
        # Ensure only one academic year is marked as current
        if self.is_current:
            AcademicYear.objects.filter(is_current=True).update(is_current=False)
        super().save(*args, **kwargs)
    
    @classmethod
    def get_or_create_current_year(cls):
        """Get or create the current academic year based on today's date."""
        from datetime import date
        today = date.today()
        
        # Academic year runs from January to December
        current_year_str = f"{today.year}-{today.year + 1}"
        
        academic_year, created = cls.objects.get_or_create(
            year=current_year_str,
            defaults={
                'start_date': date(today.year, 1, 1),
                'end_date': date(today.year, 12, 31),
                'is_current': True
            }
        )
        
        # Update is_current flag if this year exists but isn't marked as current
        if not created and not academic_year.is_current:
            cls.objects.filter(is_current=True).update(is_current=False)
            academic_year.is_current = True
            academic_year.save()
        
        return academic_year
    
    @classmethod
    def generate_years(cls, count=20):
        """Generate academic years for the next 'count' years."""
        from datetime import date
        today = date.today()
        current_year = today.year
        
        for i in range(count):
            year_start = current_year + i
            year_str = f"{year_start}-{year_start + 1}"
            
            cls.objects.get_or_create(
                year=year_str,
                defaults={
                    'start_date': date(year_start, 1, 1),
                    'end_date': date(year_start, 12, 31),
                    'is_current': (i == 0)  # First year is current
                }
            )
    
    def __str__(self):
        return self.year

class ExamType(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

# Model to track mark submissions and admin approvals
class MarkSubmission(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mark_submissions')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='submissions')
    exam_type = models.ForeignKey(ExamType, on_delete=models.CASCADE, related_name='submissions')
    student_class = models.CharField(max_length=10)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name='submissions')
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_submissions')
    approved_at = models.DateTimeField(null=True, blank=True)
    can_resubmit = models.BooleanField(default=False)  # Admin can allow resubmission
    
    class Meta:
        unique_together = ['teacher', 'subject', 'exam_type', 'student_class', 'academic_year']
    
    def __str__(self):
        return f"{self.teacher.name} - {self.subject.name} - {self.exam_type.name} - {self.student_class}"

# Marks model to store student scores
class Marks(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='marks')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='marks')
    exam_type = models.ForeignKey(ExamType, on_delete=models.CASCADE, related_name='marks')
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name='marks', null=True, blank=True)
    marks_obtained = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(100)])
    total_marks = models.PositiveIntegerField(default=100)
    teacher = models.ForeignKey(User, on_delete=models.PROTECT, related_name='marks_entered')
    remark = models.TextField(blank=True, null=True)
    grade = models.CharField(max_length=2, blank=True, null=True)

    def calculate_grade(self):
        if self.marks_obtained is None:
            return None
        percentage = (self.marks_obtained / self.total_marks) * 100
        if 80 <= percentage <= 100:
            return 'A'
        elif 65 <= percentage < 80:
            return 'B'
        elif 45 <= percentage < 65:
            return 'C'
        elif 30 <= percentage < 45:
            return 'D'
        else:
            return 'F'

    def save(self, *args, **kwargs):
        self.grade = self.calculate_grade()
        # Auto-fill remark based on grade
        if self.grade == 'F':
            self.remark = 'Fail'
        elif self.grade in ['A', 'B', 'C', 'D']:
            self.remark = 'Pass'
        super().save(*args, **kwargs)

    class Meta:
        unique_together = ('student', 'subject', 'exam_type', 'academic_year')
        verbose_name_plural = "Marks"

    def __str__(self):
        return f"{self.student} - {self.subject} ({self.exam_type}): {self.marks_obtained}"


# Messaging System Models
class Message(models.Model):
    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    )
    
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    title = models.CharField(max_length=200)
    content = models.TextField()
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='normal')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "Messages"
    
    def __str__(self):
        return f"{self.title} - {self.sender.name}"
    
    def get_unread_count(self):
        """Get count of teachers who haven't read this message"""
        return self.message_reads.filter(is_read=False).count()
    
    def get_total_recipients(self):
        """Get total count of message recipients"""
        return self.message_reads.count()


class MessageRead(models.Model):
    """Track which teachers have read which messages"""
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='message_reads')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_reads')
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('message', 'teacher')
        verbose_name_plural = "Message Reads"
    
    def __str__(self):
        status = "Read" if self.is_read else "Unread"
        return f"{self.message.title} - {self.teacher.name} ({status})"


class MessageReply(models.Model):
    """Teacher replies to admin messages"""
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='replies')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_replies')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read_by_admin = models.BooleanField(default=False)
    read_by_admin_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['created_at']
        verbose_name_plural = "Message Replies"
    
    def __str__(self):
        return f"Reply to '{self.message.title}' by {self.teacher.name}"


class AdminReply(models.Model):
    """Admin/Staff private replies to teacher replies"""
    teacher_reply = models.ForeignKey(MessageReply, on_delete=models.CASCADE, related_name='admin_replies')
    admin = models.ForeignKey(User, on_delete=models.CASCADE, related_name='admin_replies')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read_by_teacher = models.BooleanField(default=False)
    read_by_teacher_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['created_at']
        verbose_name_plural = "Admin Replies"
    
    def __str__(self):
        return f"Admin reply to {self.teacher_reply.teacher.name} on '{self.teacher_reply.message.title}'"


# School Timetable System Models
class TimeSlot(models.Model):
    """Time periods for the school day"""
    name = models.CharField(max_length=50, help_text='e.g., Period 1, Break, Lunch')
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_break = models.BooleanField(default=False, help_text='Mark as break/lunch period')
    order = models.PositiveIntegerField(default=1, help_text='Order of periods in the day')
    
    class Meta:
        ordering = ['order', 'start_time']
        verbose_name_plural = "Time Slots"
    
    def __str__(self):
        return f"{self.name} ({self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')})"
    
    @property
    def duration_minutes(self):
        """Calculate duration in minutes"""
        from datetime import datetime, timedelta
        start = datetime.combine(datetime.today(), self.start_time)
        end = datetime.combine(datetime.today(), self.end_time)
        return int((end - start).total_seconds() / 60)


class Timetable(models.Model):
    """Main timetable model created by admin"""
    TERM_CHOICES = (
        ('term_1', 'Term 1'),
        ('term_2', 'Term 2'),
        ('term_3', 'Term 3'),
    )
    
    DAY_CHOICES = (
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
    )
    
    name = models.CharField(max_length=200, help_text='e.g., Form 1 - Term 1 Timetable')
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name='timetables')
    term = models.CharField(max_length=10, choices=TERM_CHOICES)
    student_class = models.CharField(max_length=20, choices=Student.CLASS_CHOICES)
    effective_from = models.DateField(help_text='When this timetable becomes active')
    effective_to = models.DateField(help_text='When this timetable expires')
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_timetables')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True, help_text='Additional notes or instructions')
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['academic_year', 'term', 'student_class']
        verbose_name_plural = "Timetables"
    
    def __str__(self):
        return f"{self.name} ({self.academic_year.year})"
    
    def get_total_periods(self):
        """Get total number of teaching periods (excluding breaks)"""
        return self.timetable_entries.filter(time_slot__is_break=False).count()
    
    def get_teachers_involved(self):
        """Get all teachers involved in this timetable"""
        return User.objects.filter(
            role='teacher',
            timetable_entries__timetable=self
        ).distinct()


class TimetableEntry(models.Model):
    """Individual timetable entries for each period"""
    timetable = models.ForeignKey(Timetable, on_delete=models.CASCADE, related_name='timetable_entries')
    day_of_week = models.CharField(max_length=10, choices=Timetable.DAY_CHOICES)
    time_slot = models.ForeignKey(TimeSlot, on_delete=models.CASCADE, related_name='timetable_entries')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='timetable_entries', null=True, blank=True)
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='timetable_entries', null=True, blank=True)
    room_number = models.CharField(max_length=50, blank=True, help_text='Classroom or venue')
    notes = models.TextField(blank=True, help_text='Special instructions for this period')
    
    class Meta:
        ordering = ['day_of_week', 'time_slot__order']
        unique_together = ['timetable', 'day_of_week', 'time_slot']
        verbose_name_plural = "Timetable Entries"
    
    def __str__(self):
        if self.time_slot.is_break:
            return f"{self.timetable.student_class} - {self.get_day_of_week_display()} {self.time_slot.name}"
        return f"{self.timetable.student_class} - {self.get_day_of_week_display()} {self.time_slot.name}: {self.subject.name if self.subject else 'Free'} ({self.teacher.name if self.teacher else 'No Teacher'})"
    
    def is_free_period(self):
        """Check if this is a free period"""
        return not self.subject and not self.time_slot.is_break


class TimetableNotification(models.Model):
    """Notifications sent to teachers about timetable updates"""
    NOTIFICATION_TYPES = (
        ('new_timetable', 'New Timetable'),
        ('timetable_update', 'Timetable Update'),
        ('timetable_cancelled', 'Timetable Cancelled'),
        ('schedule_change', 'Schedule Change'),
    )
    
    timetable = models.ForeignKey(Timetable, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    sent_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_timetable_notifications')
    sent_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-sent_at']
        verbose_name_plural = "Timetable Notifications"
    
    def __str__(self):
        return f"{self.title} - {self.timetable.name}"
    
    def get_recipients(self):
        """Get all teachers who should receive this notification"""
        return self.timetable.get_teachers_involved()


class TimetableNotificationRead(models.Model):
    """Track which teachers have read timetable notifications"""
    notification = models.ForeignKey(TimetableNotification, on_delete=models.CASCADE, related_name='notification_reads')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='timetable_notification_reads')
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('notification', 'teacher')
        verbose_name_plural = "Timetable Notification Reads"
    
    def __str__(self):
        status = "Read" if self.is_read else "Unread"
        return f"{self.notification.title} - {self.teacher.name} ({status})"

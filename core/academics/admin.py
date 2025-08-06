from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    User, Subject, Student, ExamType, Marks, AcademicYear, MarkSubmission, 
    Message, MessageRead, MessageReply, AdminReply,
    TimeSlot, Timetable, TimetableEntry, TimetableNotification, TimetableNotificationRead
)

class CustomUserAdmin(UserAdmin):
    model = User
    list_display = ('email', 'username', 'first_name', 'last_name', 'role', 'is_staff')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
        ('Roles', {'fields': ('role', 'subjects_taught', 'classes_assigned')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('role', 'subjects_taught', 'classes_assigned')}),
    )

class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
    ordering = ['name']


class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ('year', 'start_date', 'end_date', 'is_current')
    list_filter = ('is_current',)
    ordering = ['-start_date']

class MarksAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'exam_type', 'academic_year', 'marks_obtained', 'grade')
    list_filter = ('academic_year', 'subject', 'exam_type', 'grade')
    search_fields = ('student__name', 'student__admission_number')

class MarkSubmissionAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'subject', 'exam_type', 'student_class', 'academic_year', 'submitted_at', 'is_approved', 'can_resubmit')
    list_filter = ('is_approved', 'can_resubmit', 'academic_year', 'subject', 'exam_type', 'student_class')
    search_fields = ('teacher__name', 'teacher__email', 'subject__name')
    readonly_fields = ('submitted_at',)
    actions = ['approve_submissions', 'allow_resubmission', 'block_resubmission']
    
    def approve_submissions(self, request, queryset):
        from django.utils import timezone
        updated = queryset.update(is_approved=True, approved_by=request.user, approved_at=timezone.now())
        self.message_user(request, f'{updated} submissions approved.')
    approve_submissions.short_description = "Approve selected submissions"
    
    def allow_resubmission(self, request, queryset):
        updated = queryset.update(can_resubmit=True)
        self.message_user(request, f'{updated} submissions enabled for resubmission.')
    allow_resubmission.short_description = "Allow resubmission for selected submissions"
    
    def block_resubmission(self, request, queryset):
        updated = queryset.update(can_resubmit=False)
        self.message_user(request, f'{updated} submissions blocked from resubmission.')
    block_resubmission.short_description = "Block resubmission for selected submissions"

class MessageReadInline(admin.TabularInline):
    model = MessageRead
    extra = 0
    readonly_fields = ('teacher', 'is_read', 'read_at', 'created_at')
    can_delete = False

class MessageAdmin(admin.ModelAdmin):
    list_display = ('title', 'sender', 'priority', 'created_at', 'get_total_recipients', 'get_unread_count', 'is_active')
    list_filter = ('priority', 'is_active', 'created_at', 'sender')
    search_fields = ('title', 'content', 'sender__name')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [MessageReadInline]
    
    def save_model(self, request, obj, form, change):
        if not change:  # If creating a new message
            obj.sender = request.user
        super().save_model(request, obj, form, change)
        
        # Create MessageRead entries for all teachers
        if not change:  # Only for new messages
            from django.utils import timezone
            teachers = User.objects.filter(role='teacher')
            message_reads = []
            for teacher in teachers:
                message_reads.append(MessageRead(
                    message=obj,
                    teacher=teacher,
                    is_read=False
                ))
            MessageRead.objects.bulk_create(message_reads)

class MessageReadAdmin(admin.ModelAdmin):
    list_display = ('message', 'teacher', 'is_read', 'read_at', 'created_at')
    list_filter = ('is_read', 'created_at', 'message__priority')
    search_fields = ('message__title', 'teacher__name', 'teacher__email')
    readonly_fields = ('created_at',)

class MessageReplyAdmin(admin.ModelAdmin):
    list_display = ('message', 'teacher', 'content_preview', 'created_at', 'is_read_by_admin', 'read_by_admin_at')
    list_filter = ('is_read_by_admin', 'created_at', 'message__priority')
    search_fields = ('message__title', 'teacher__name', 'teacher__email', 'content')
    readonly_fields = ('created_at',)
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content Preview'

class AdminReplyAdmin(admin.ModelAdmin):
    list_display = ('teacher_reply', 'admin', 'content_preview', 'created_at', 'is_read_by_teacher', 'read_by_teacher_at')
    list_filter = ('is_read_by_teacher', 'created_at', 'teacher_reply__message__priority')
    search_fields = ('teacher_reply__message__title', 'teacher_reply__teacher__name', 'admin__name', 'content')
    readonly_fields = ('created_at',)
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content Preview'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('teacher_reply__message', 'teacher_reply__teacher', 'admin')


# Timetable Admin Classes
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_time', 'end_time', 'duration_minutes', 'is_break', 'order')
    list_filter = ('is_break',)
    ordering = ['order']
    search_fields = ('name',)


class TimetableEntryInline(admin.TabularInline):
    model = TimetableEntry
    extra = 0
    fields = ('day_of_week', 'time_slot', 'subject', 'teacher', 'room_number')
    # Remove autocomplete_fields to avoid search_fields requirement


class TimetableAdmin(admin.ModelAdmin):
    list_display = ('name', 'academic_year', 'term', 'student_class', 'effective_from', 'effective_to', 'is_active', 'created_by', 'created_at')
    list_filter = ('academic_year', 'term', 'student_class', 'is_active', 'created_at')
    search_fields = ('name', 'student_class', 'notes')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [TimetableEntryInline]
    date_hierarchy = 'created_at'
    
    def save_model(self, request, obj, form, change):
        if not change:  # If creating a new timetable
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class TimetableEntryAdmin(admin.ModelAdmin):
    list_display = ('timetable', 'day_of_week', 'time_slot', 'subject', 'teacher', 'room_number')
    list_filter = ('timetable__academic_year', 'timetable__term', 'day_of_week', 'time_slot', 'subject')
    search_fields = ('timetable__name', 'subject__name', 'teacher__first_name', 'teacher__last_name', 'room_number')
    # Remove autocomplete_fields to avoid search_fields requirement for related models


class TimetableNotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'timetable', 'notification_type', 'sent_by', 'sent_at', 'get_read_count')
    list_filter = ('notification_type', 'sent_at', 'timetable__academic_year')
    search_fields = ('title', 'message', 'timetable__name')
    readonly_fields = ('sent_at',)
    
    def get_read_count(self, obj):
        total = obj.notification_reads.count()
        read = obj.notification_reads.filter(is_read=True).count()
        return f"{read}/{total}"
    get_read_count.short_description = 'Read Status'


class TimetableNotificationReadAdmin(admin.ModelAdmin):
    list_display = ('notification', 'teacher', 'is_read', 'read_at', 'created_at')
    list_filter = ('is_read', 'created_at', 'notification__notification_type')
    search_fields = ('notification__title', 'teacher__first_name', 'teacher__last_name')
    readonly_fields = ('created_at',)

admin.site.register(User, CustomUserAdmin)
admin.site.register(Subject, SubjectAdmin)
admin.site.register(Student)
admin.site.register(ExamType)
admin.site.register(Marks, MarksAdmin)
admin.site.register(AcademicYear, AcademicYearAdmin)
admin.site.register(MarkSubmission, MarkSubmissionAdmin)
admin.site.register(Message, MessageAdmin)
admin.site.register(MessageRead, MessageReadAdmin)
admin.site.register(MessageReply, MessageReplyAdmin)
admin.site.register(AdminReply, AdminReplyAdmin)

# Timetable Models
admin.site.register(TimeSlot, TimeSlotAdmin)
admin.site.register(Timetable, TimetableAdmin)
admin.site.register(TimetableEntry, TimetableEntryAdmin)
admin.site.register(TimetableNotification, TimetableNotificationAdmin)
admin.site.register(TimetableNotificationRead, TimetableNotificationReadAdmin)

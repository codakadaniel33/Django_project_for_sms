from django.urls import path
from . import views
from . import timetable_views

app_name = 'staff_portal'

urlpatterns = [
    path('register/', views.staff_register, name='register'),
    path('login/', views.staff_login, name='login'),
    path('logout/', views.staff_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('register-student/', views.register_student, name='register_student'),
    path('view-results/', views.view_results, name='view_results'),
    path('student/<int:student_id>/', views.student_result_slip, name='student_result_slip'),
    path('student/<int:student_id>/print/', views.student_result_slip_print, name='student_result_slip_print'),
    path('edit-mark/<int:mark_id>/', views.edit_mark, name='edit_mark'),
    path('delete-mark/<int:mark_id>/', views.delete_mark, name='delete_mark'),
    path('edit-student/<int:student_id>/', views.edit_student, name='edit_student'),
    path('delete-student/<int:student_id>/', views.delete_student, name='delete_student'),
    path('profile/', views.profile, name='profile'),
    path('manage-submissions/', views.manage_submissions, name='manage_submissions'),
    path('approve-submission/<int:submission_id>/', views.approve_submission, name='approve_submission'),
    path('allow-resubmission/<int:submission_id>/', views.allow_resubmission, name='allow_resubmission'),
    path('block-resubmission/<int:submission_id>/', views.block_resubmission, name='block_resubmission'),
    
    # Messaging URLs
    path('messages/', views.manage_messages, name='manage_messages'),
    path('messages/create/', views.create_message, name='create_message'),
    path('messages/<int:message_id>/', views.message_detail, name='message_detail'),
    path('messages/<int:message_id>/toggle/', views.toggle_message_status, name='toggle_message_status'),
    path('message-analytics/', views.message_analytics, name='message_analytics'),
    path('academic-analytics/', views.academic_analytics, name='academic_analytics'),
    path('replies/<int:reply_id>/mark-read/', views.mark_reply_as_read, name='mark_reply_as_read'),
    path('replies/<int:reply_id>/admin-reply/', views.admin_reply_to_teacher, name='admin_reply_to_teacher'),
    path('replies/<int:reply_id>/view-admin-replies/', views.view_admin_replies, name='view_admin_replies'),
    
    # Timetable Management URLs
    path('timetables/', timetable_views.manage_timetables, name='manage_timetables'),
    path('timetables/create/', timetable_views.create_timetable, name='create_timetable'),
    path('timetables/<int:timetable_id>/', timetable_views.view_timetable, name='view_timetable'),
    path('timetables/<int:timetable_id>/edit/', timetable_views.edit_timetable, name='edit_timetable'),
    path('timetables/<int:timetable_id>/delete/', timetable_views.delete_timetable, name='delete_timetable'),
    path('timetables/<int:timetable_id>/entries/', timetable_views.edit_timetable_entries, name='edit_timetable_entries'),
    path('timetables/<int:timetable_id>/editor/', timetable_views.edit_timetable_interactive, name='edit_timetable_interactive'),
    path('timetables/<int:timetable_id>/publish/', timetable_views.publish_timetable_view, name='publish_timetable'),
    path('timetables/<int:timetable_id>/toggle-status/', timetable_views.toggle_timetable_status, name='toggle_timetable_status'),
    
    # Time Slot Management URLs
    path('time-slots/', timetable_views.manage_time_slots, name='manage_time_slots'),
    path('time-slots/create/', timetable_views.create_time_slot, name='create_time_slot'),
    path('time-slots/<int:slot_id>/edit/', timetable_views.edit_time_slot, name='edit_time_slot'),
    path('time-slots/<int:slot_id>/delete/', timetable_views.delete_time_slot, name='delete_time_slot'),
    path('time-slots/create-standard/', timetable_views.create_standard_schedule, name='create_standard_schedule'),
    
    # Timetable Notification URLs
    path('timetables/<int:timetable_id>/notify/', timetable_views.send_timetable_notification, name='send_timetable_notification'),
    path('timetable-notifications/', timetable_views.timetable_notifications, name='timetable_notifications'),
    
    # AJAX URLs
    path('ajax/teacher-subjects/', timetable_views.get_teacher_subjects, name='get_teacher_subjects'),
    path('ajax/teachers-for-subject/<int:subject_id>/', timetable_views.get_teachers_for_subject, name='get_teachers_for_subject'),
]

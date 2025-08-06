from django.urls import path
from . import views
from . import timetable_views

app_name = 'teacher_portal'

urlpatterns = [
    path('register/', views.teacher_register, name='register'),
    path('login/', views.teacher_login, name='login'),
    path('logout/', views.teacher_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('class/<str:class_name>/subject/<int:subject_id>/', views.enter_marks, name='enter_marks'),
    path('class/<str:class_name>/subject/<int:subject_id>/students/', views.class_student_list, name='class_student_list'),
    path('class/<str:class_name>/subject/<int:subject_id>/delete/<int:student_id>/', views.delete_pending_mark, name='delete_pending_mark'),
    path('class/<str:class_name>/subject/<int:subject_id>/edit/<int:student_id>/', views.edit_pending_mark, name='edit_pending_mark'),
    path('profile/', views.profile, name='profile'),
    path('debug/', views.debug_submissions, name='debug_submissions'),
    
    # Messaging URLs
    path('messages/', views.messages_list, name='messages_list'),
    path('messages/<int:message_id>/', views.message_detail, name='message_detail'),
    path('messages/<int:message_id>/reply/', views.reply_to_message, name='reply_to_message'),
    path('unread-messages-dashboard/', views.unread_messages_dashboard, name='unread_messages_dashboard'),
    path('api/unread-messages-count/', views.get_unread_messages_count, name='get_unread_messages_count'),
    
    # Timetable URLs
    path('timetables/', timetable_views.my_timetables, name='my_timetables'),
    path('timetables/<int:timetable_id>/', timetable_views.view_my_timetable, name='view_my_timetable'),
    path('weekly-schedule/', timetable_views.my_weekly_schedule, name='my_weekly_schedule'),
    path('timetable-notifications/', timetable_views.timetable_notifications, name='timetable_notifications'),
    path('timetable-notifications/<int:notification_id>/', timetable_views.notification_detail, name='timetable_notification_detail'),
    
    # AJAX URLs for timetables
    path('api/daily-schedule/', timetable_views.get_daily_schedule, name='get_daily_schedule'),
    path('api/unread-timetable-notifications/', timetable_views.get_unread_timetable_notifications_count, name='get_unread_timetable_notifications_count'),
]

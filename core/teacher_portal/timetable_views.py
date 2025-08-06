from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q
from academics.models import (
    Timetable, TimetableEntry, TimetableNotification,
    TimetableNotificationRead, TimeSlot, AcademicYear
)


@login_required
def my_timetables(request):
    """View teacher's assigned timetables"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    # Get current academic year
    current_academic_year = AcademicYear.objects.filter(is_current=True).first()
    if not current_academic_year:
        current_academic_year = AcademicYear.objects.first()
    
    # Get timetables where this teacher is assigned
    teacher_timetables = Timetable.objects.filter(
        timetable_entries__teacher=request.user,
        is_active=True
    ).distinct().select_related('academic_year').order_by('-created_at')
    
    # Filter by academic year if specified
    selected_year = request.GET.get('academic_year')
    if selected_year:
        try:
            selected_year_obj = AcademicYear.objects.get(id=selected_year)
            teacher_timetables = teacher_timetables.filter(academic_year=selected_year_obj)
        except AcademicYear.DoesNotExist:
            selected_year_obj = current_academic_year
    else:
        selected_year_obj = current_academic_year
        teacher_timetables = teacher_timetables.filter(academic_year=current_academic_year)
    
    # Add statistics for each timetable
    for timetable in teacher_timetables:
        teacher_periods = TimetableEntry.objects.filter(
            timetable=timetable,
            teacher=request.user,
            time_slot__is_break=False
        ).count()
        timetable.teacher_periods_count = teacher_periods
    
    # Get all academic years for filter
    academic_years = AcademicYear.objects.all().order_by('-start_date')
    
    context = {
        'teacher_timetables': teacher_timetables,
        'current_academic_year': current_academic_year,
        'selected_year': selected_year_obj,
        'academic_years': academic_years,
        'total_timetables': teacher_timetables.count(),
    }
    return render(request, 'teacher_portal/timetable/my_timetables.html', context)


@login_required
def view_my_timetable(request, timetable_id):
    """View detailed teacher's timetable"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    timetable = get_object_or_404(Timetable, id=timetable_id)
    
    # Check if teacher is involved in this timetable
    teacher_entries = TimetableEntry.objects.filter(
        timetable=timetable,
        teacher=request.user
    )
    
    if not teacher_entries.exists():
        messages.error(request, 'You are not assigned to this timetable.')
        return redirect('teacher_portal:my_timetables')
    
    # Get all entries for this timetable (to show complete schedule)
    all_entries = TimetableEntry.objects.filter(timetable=timetable).select_related(
        'time_slot', 'subject', 'teacher'
    ).order_by('day_of_week', 'time_slot__order')
    
    # Organize entries by day
    days_data = {}
    teacher_schedule = {}
    
    for day_code, day_name in Timetable.DAY_CHOICES:
        day_entries = all_entries.filter(day_of_week=day_code)
        days_data[day_code] = {
            'name': day_name,
            'entries': day_entries
        }
        
        # Get teacher's specific schedule for this day
        teacher_day_entries = day_entries.filter(teacher=request.user)
        teacher_schedule[day_code] = {
            'name': day_name,
            'entries': teacher_day_entries,
            'periods_count': teacher_day_entries.filter(time_slot__is_break=False).count()
        }
    
    # Get time slots for table headers
    time_slots = TimeSlot.objects.all().order_by('order')
    
    # Calculate teacher's statistics
    total_teacher_periods = teacher_entries.filter(time_slot__is_break=False).count()
    subjects_taught = teacher_entries.filter(
        subject__isnull=False
    ).values_list('subject__name', flat=True).distinct()
    
    # Get teacher's weekly schedule summary
    weekly_summary = []
    for day_code, day_name in Timetable.DAY_CHOICES:
        day_periods = teacher_entries.filter(
            day_of_week=day_code,
            time_slot__is_break=False
        ).select_related('time_slot', 'subject')
        
        if day_periods.exists():
            weekly_summary.append({
                'day': day_name,
                'periods': day_periods,
                'count': day_periods.count()
            })
    
    context = {
        'timetable': timetable,
        'days_data': days_data,
        'teacher_schedule': teacher_schedule,
        'time_slots': time_slots,
        'total_teacher_periods': total_teacher_periods,
        'subjects_taught': list(subjects_taught),
        'weekly_summary': weekly_summary,
    }
    return render(request, 'teacher_portal/timetable/view_my_timetable.html', context)


@login_required
def my_weekly_schedule(request):
    """View teacher's current weekly schedule"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    # Get current academic year
    current_academic_year = AcademicYear.objects.filter(is_current=True).first()
    if not current_academic_year:
        current_academic_year = AcademicYear.objects.first()
    
    # Get active timetables for current academic year where teacher is assigned
    active_timetables = Timetable.objects.filter(
        timetable_entries__teacher=request.user,
        is_active=True,
        academic_year=current_academic_year,
        effective_from__lte=timezone.now().date(),
        effective_to__gte=timezone.now().date()
    ).distinct()
    
    # Combine all teacher's entries from active timetables
    teacher_entries = TimetableEntry.objects.filter(
        timetable__in=active_timetables,
        teacher=request.user
    ).select_related('time_slot', 'subject', 'timetable').order_by('day_of_week', 'time_slot__order')
    
    # Organize by day and time slot
    weekly_schedule = {}
    time_slots = TimeSlot.objects.all().order_by('order')
    
    for day_code, day_name in Timetable.DAY_CHOICES:
        day_entries = teacher_entries.filter(day_of_week=day_code)
        
        # Create a schedule grid for this day
        day_schedule = []
        for time_slot in time_slots:
            entry = day_entries.filter(time_slot=time_slot).first()
            day_schedule.append({
                'time_slot': time_slot,
                'entry': entry,
                'is_free': not entry or (entry and not entry.subject and not time_slot.is_break),
                'is_break': time_slot.is_break
            })
        
        weekly_schedule[day_code] = {
            'name': day_name,
            'schedule': day_schedule,
            'total_periods': day_entries.filter(time_slot__is_break=False).count()
        }
    
    # Calculate weekly statistics
    total_weekly_periods = teacher_entries.filter(time_slot__is_break=False).count()
    subjects_this_week = teacher_entries.filter(
        subject__isnull=False
    ).values_list('subject__name', flat=True).distinct()
    
    classes_taught = teacher_entries.values_list(
        'timetable__student_class', flat=True
    ).distinct()
    
    context = {
        'weekly_schedule': weekly_schedule,
        'time_slots': time_slots,
        'current_academic_year': current_academic_year,
        'total_weekly_periods': total_weekly_periods,
        'subjects_this_week': list(subjects_this_week),
        'classes_taught': list(classes_taught),
        'active_timetables': active_timetables,
    }
    return render(request, 'teacher_portal/timetable/weekly_schedule.html', context)


@login_required
def timetable_notifications(request):
    """View teacher's timetable notifications"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    # Get all notifications for this teacher
    notification_reads = TimetableNotificationRead.objects.filter(
        teacher=request.user
    ).select_related('notification', 'notification__timetable', 'notification__sent_by').order_by('-notification__sent_at')
    
    # Mark notifications as read when viewed
    unread_notifications = notification_reads.filter(is_read=False)
    if unread_notifications.exists():
        unread_notifications.update(is_read=True, read_at=timezone.now())
    
    # Separate by read status for display
    recent_notifications = notification_reads[:10]  # Show 10 most recent
    
    context = {
        'notification_reads': recent_notifications,
        'total_notifications': notification_reads.count(),
        'unread_count': 0,  # All marked as read now
    }
    return render(request, 'teacher_portal/timetable/timetable_notifications.html', context)


@login_required
def notification_detail(request, notification_id):
    """View detailed timetable notification"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    notification_read = get_object_or_404(
        TimetableNotificationRead,
        notification_id=notification_id,
        teacher=request.user
    )
    
    # Mark as read if not already
    if not notification_read.is_read:
        notification_read.is_read = True
        notification_read.read_at = timezone.now()
        notification_read.save()
    
    notification = notification_read.notification
    timetable = notification.timetable
    
    # Check if teacher is involved in this timetable
    teacher_entries = TimetableEntry.objects.filter(
        timetable=timetable,
        teacher=request.user
    ).select_related('time_slot', 'subject')
    
    context = {
        'notification': notification,
        'timetable': timetable,
        'teacher_entries': teacher_entries,
        'teacher_periods_count': teacher_entries.filter(time_slot__is_break=False).count(),
    }
    return render(request, 'teacher_portal/timetable/notification_detail.html', context)


@login_required
def my_weekly_schedule(request):
    """View teacher's weekly schedule"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    # Get current academic year
    current_academic_year = AcademicYear.objects.filter(is_current=True).first()
    if not current_academic_year:
        current_academic_year = AcademicYear.objects.first()
    
    # Get teacher's active timetables
    teacher_timetables = Timetable.objects.filter(
        timetable_entries__teacher=request.user,
        is_active=True
    ).distinct().select_related('academic_year')
    
    # Get all time slots
    time_slots = TimeSlot.objects.all().order_by('order')
    
    # Get teacher's entries for active timetables
    teacher_entries = TimetableEntry.objects.filter(
        teacher=request.user,
        timetable__is_active=True
    ).select_related('time_slot', 'subject', 'timetable').order_by('day_of_week', 'time_slot__order')
    
    # Organize schedule by day and time slot
    days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
    schedule = {}
    
    for day in days:
        schedule[day] = {}
        for time_slot in time_slots:
            schedule[day][time_slot.id] = None
    
    # Fill in the schedule
    for entry in teacher_entries:
        day = entry.day_of_week
        if day in schedule:
            schedule[day][entry.time_slot.id] = entry
    
    context = {
        'teacher_timetables': teacher_timetables,
        'time_slots': time_slots,
        'schedule': schedule,
        'days': days,
        'current_academic_year': current_academic_year,
    }
    return render(request, 'teacher_portal/timetable/my_weekly_schedule.html', context)


# AJAX Views
@login_required
def get_daily_schedule(request):
    """Get teacher's schedule for a specific day (AJAX)"""
    if request.user.role != 'teacher':
        return JsonResponse({'success': False, 'message': 'Unauthorized'})
    
    day = request.GET.get('day')
    date_str = request.GET.get('date')  # Optional: for future date-specific schedules
    
    if not day:
        return JsonResponse({'success': False, 'message': 'Day parameter required'})
    
    # Get current academic year
    current_academic_year = AcademicYear.objects.filter(is_current=True).first()
    
    # Get active timetables for the teacher
    active_timetables = Timetable.objects.filter(
        timetable_entries__teacher=request.user,
        is_active=True,
        academic_year=current_academic_year,
        effective_from__lte=timezone.now().date(),
        effective_to__gte=timezone.now().date()
    ).distinct()
    
    # Get teacher's entries for the specified day
    day_entries = TimetableEntry.objects.filter(
        timetable__in=active_timetables,
        teacher=request.user,
        day_of_week=day
    ).select_related('time_slot', 'subject', 'timetable').order_by('time_slot__order')
    
    # Format response
    schedule_data = []
    for entry in day_entries:
        schedule_data.append({
            'time_slot': {
                'name': entry.time_slot.name,
                'start_time': entry.time_slot.start_time.strftime('%H:%M'),
                'end_time': entry.time_slot.end_time.strftime('%H:%M'),
                'is_break': entry.time_slot.is_break
            },
            'subject': entry.subject.name if entry.subject else None,
            'class': entry.timetable.student_class,
            'room': entry.room_number,
            'notes': entry.notes,
            'timetable_name': entry.timetable.name
        })
    
    return JsonResponse({
        'success': True,
        'day': day,
        'schedule': schedule_data,
        'total_periods': len([s for s in schedule_data if not s['time_slot']['is_break']])
    })


@login_required
def get_unread_timetable_notifications_count(request):
    """Get count of unread timetable notifications (AJAX)"""
    if request.user.role != 'teacher':
        return JsonResponse({'count': 0})
    
    unread_count = TimetableNotificationRead.objects.filter(
        teacher=request.user,
        is_read=False
    ).count()
    
    return JsonResponse({'count': unread_count})

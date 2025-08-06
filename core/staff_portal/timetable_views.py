import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q, Count
from django.core.paginator import Paginator
from academics.models import (
    TimeSlot, Timetable, TimetableEntry, TimetableNotification,
    TimetableNotificationRead, User, Subject, AcademicYear
)
from django.db.models import Q
from .timetable_forms import (
    TimeSlotForm, TimetableForm, TimetableEntryForm, BulkTimetableEntryForm,
    TimetableNotificationForm, TimetableFilterForm
)


def is_staff(user):
    return user.is_authenticated and user.role == 'staff'


def assign_timetable_to_teachers(timetable):
    """Send timetable notification to the class teacher (form teacher) of the specific class"""
    notifications_sent = []
    
    # Find the class teacher for this specific class
    class_teacher = User.objects.filter(
        role='teacher',
        classes_assigned__icontains=timetable.student_class
    ).first()
    
    if not class_teacher:
        # If no specific class teacher found, fallback to all teachers assigned to periods
        assigned_teachers = User.objects.filter(
            role='teacher',
            timetableentry__timetable=timetable
        ).distinct()
    else:
        assigned_teachers = [class_teacher]
    
    if assigned_teachers:
        # Create a single notification for this timetable
        notification, notification_created = TimetableNotification.objects.get_or_create(
            timetable=timetable,
            notification_type='new_timetable',
            defaults={
                'title': f'New Timetable: {timetable.student_class} - {timetable.get_term_display()}',
                'message': f'A new timetable has been published for {timetable.student_class} ({timetable.get_term_display()}, {timetable.academic_year.year}). As the class teacher, please review the schedule and inform your students.',
                'sent_by': timetable.created_by
            }
        )
        
        # Create notification read records for the class teacher(s)
        for teacher in assigned_teachers:
            read_record, created = TimetableNotificationRead.objects.get_or_create(
                notification=notification,
                teacher=teacher,
                defaults={'is_read': False}
            )
            
            if created:
                notifications_sent.append(teacher)
    
    return notifications_sent


def publish_timetable(timetable):
    """Publish timetable and notify all relevant teachers"""
    # Activate the timetable
    timetable.is_active = True
    timetable.save()
    
    # Assign to teachers and send notifications
    notified_teachers = assign_timetable_to_teachers(timetable)
    
    return notified_teachers


# Time Slot Management Views
@user_passes_test(is_staff)
def manage_time_slots(request):
    """View and manage time slots"""
    time_slots = TimeSlot.objects.all().order_by('order')
    
    context = {
        'time_slots': time_slots,
        'total_slots': time_slots.count(),
        'teaching_periods': time_slots.filter(is_break=False).count(),
        'break_periods': time_slots.filter(is_break=True).count(),
    }
    return render(request, 'staff_portal/timetable/manage_time_slots.html', context)


@user_passes_test(is_staff)
def create_time_slot(request):
    """Create a new time slot"""
    if request.method == 'POST':
        form = TimeSlotForm(request.POST)
        if form.is_valid():
            time_slot = form.save()
            messages.success(request, f'Time slot "{time_slot.name}" has been created successfully!')
            return redirect('staff_portal:manage_time_slots')
    else:
        form = TimeSlotForm()
    
    context = {
        'form': form,
        'page_title': 'Create Time Slot',
        'form_action': 'Create'
    }
    return render(request, 'staff_portal/timetable/time_slot_form.html', context)


@user_passes_test(is_staff)
def edit_time_slot(request, slot_id):
    """Edit an existing time slot"""
    time_slot = get_object_or_404(TimeSlot, id=slot_id)
    
    if request.method == 'POST':
        form = TimeSlotForm(request.POST, instance=time_slot)
        if form.is_valid():
            updated_slot = form.save()
            messages.success(request, f'Time slot "{updated_slot.name}" has been updated successfully!')
            return redirect('staff_portal:manage_time_slots')
    else:
        form = TimeSlotForm(instance=time_slot)
    
    context = {
        'form': form,
        'time_slot': time_slot,
        'page_title': 'Edit Time Slot',
        'form_action': 'Update'
    }
    return render(request, 'staff_portal/timetable/time_slot_form.html', context)


@user_passes_test(is_staff)
def delete_time_slot(request, slot_id):
    """Delete a time slot"""
    time_slot = get_object_or_404(TimeSlot, id=slot_id)
    
    if request.method == 'POST':
        slot_name = time_slot.name
        time_slot.delete()
        messages.success(request, f'Time slot "{slot_name}" has been deleted successfully!')
        return redirect('staff_portal:manage_time_slots')
    
    # Check if time slot is being used
    entries_count = TimetableEntry.objects.filter(time_slot=time_slot).count()
    
    context = {
        'time_slot': time_slot,
        'entries_count': entries_count,
        'can_delete': entries_count == 0
    }
    return render(request, 'staff_portal/timetable/delete_time_slot.html', context)


# Timetable Management Views
@user_passes_test(is_staff)
def manage_timetables(request):
    """View and manage all timetables"""
    form = TimetableFilterForm(request.GET)
    timetables = Timetable.objects.all().select_related('academic_year', 'created_by')
    
    # Apply filters
    if form.is_valid():
        if form.cleaned_data.get('academic_year'):
            timetables = timetables.filter(academic_year=form.cleaned_data['academic_year'])
        
        if form.cleaned_data.get('term'):
            timetables = timetables.filter(term=form.cleaned_data['term'])
        
        if form.cleaned_data.get('student_class'):
            timetables = timetables.filter(student_class=form.cleaned_data['student_class'])
        
        if form.cleaned_data.get('is_active'):
            is_active = form.cleaned_data['is_active'] == 'true'
            timetables = timetables.filter(is_active=is_active)
    
    # Pagination
    paginator = Paginator(timetables, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'form': form,
        'page_obj': page_obj,
        'timetables': page_obj,  # For backward compatibility
        'total_timetables': timetables.count(),
        'active_timetables': timetables.filter(is_active=True).count(),
        'is_paginated': page_obj.has_other_pages,
    }
    return render(request, 'staff_portal/timetable/manage_timetables.html', context)


@user_passes_test(is_staff)
def create_timetable(request):
    """Create a new timetable"""
    if request.method == 'POST':
        form = TimetableForm(request.POST)
        if form.is_valid():
            timetable = form.save(commit=False)
            timetable.created_by = request.user
            timetable.save()
            messages.success(request, f'Timetable "{timetable.name}" has been created successfully!')
            return redirect('staff_portal:view_timetable', timetable_id=timetable.id)
        else:
            # Add error messages for better debugging
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = TimetableForm()
    
    # Get time slots for preview grid
    time_slots = TimeSlot.objects.all().order_by('order')
    
    # Create preview grid structure
    weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
    day_names = {
        'monday': 'Monday',
        'tuesday': 'Tuesday', 
        'wednesday': 'Wednesday',
        'thursday': 'Thursday',
        'friday': 'Friday'
    }
    
    # Create empty timetable grid for preview
    preview_grid = []
    for time_slot in time_slots:
        row = {
            'time_slot': time_slot,
            'periods': {}
        }
        for day in weekdays:
            # Create empty period structure
            row['periods'][day] = {
                'subject': None,
                'teacher': None,
                'room_number': '',
                'is_break': time_slot.is_break
            }
        preview_grid.append(row)
    
    context = {
        'form': form,
        'page_title': 'Create Timetable',
        'form_action': 'Create',
        'time_slots': time_slots,
        'preview_grid': preview_grid,
        'weekdays': weekdays,
        'day_names': day_names,
        'show_preview': time_slots.exists(),
    }
    return render(request, 'staff_portal/timetable/timetable_form.html', context)


@user_passes_test(is_staff)
def edit_timetable(request, timetable_id):
    """Edit an existing timetable"""
    timetable = get_object_or_404(Timetable, id=timetable_id)
    
    if request.method == 'POST':
        form = TimetableForm(request.POST, instance=timetable)
        if form.is_valid():
            updated_timetable = form.save()
            messages.success(request, f'Timetable "{updated_timetable.name}" has been updated successfully!')
            return redirect('staff_portal:manage_timetables')
    else:
        form = TimetableForm(instance=timetable)
    
    context = {
        'form': form,
        'timetable': timetable,
        'page_title': 'Edit Timetable',
        'form_action': 'Update'
    }
    return render(request, 'staff_portal/timetable/timetable_form.html', context)


@user_passes_test(is_staff)
def view_timetable(request, timetable_id):
    """View a complete timetable"""
    timetable = get_object_or_404(Timetable, id=timetable_id)
    
    # Get all time slots
    time_slots = TimeSlot.objects.all().order_by('order')
    
    # Create timetable grid - ensure all entries exist
    weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
    
    # Create empty entries if they don't exist
    for day in weekdays:
        for time_slot in time_slots:
            TimetableEntry.objects.get_or_create(
                timetable=timetable,
                day_of_week=day,
                time_slot=time_slot,
                defaults={
                    'subject': None,
                    'teacher': None,
                    'room_number': '',
                    'notes': ''
                }
            )
    
    # Get all entries organized by day and time slot
    entries = TimetableEntry.objects.filter(timetable=timetable).select_related(
        'time_slot', 'subject', 'teacher'
    ).order_by('day_of_week', 'time_slot__order')
    
    # Create timetable grid structure
    timetable_grid = []
    for time_slot in time_slots:
        row = {
            'time_slot': time_slot,
            'periods': {}
        }
        for day in weekdays:
            entry = entries.filter(day_of_week=day, time_slot=time_slot).first()
            row['periods'][day] = entry
        timetable_grid.append(row)
    
    # Get statistics
    total_periods = entries.filter(time_slot__is_break=False, subject__isnull=False).count()
    teachers_involved = timetable.get_teachers_involved()
    
    # Day names for display
    day_names = {
        'monday': 'Monday',
        'tuesday': 'Tuesday', 
        'wednesday': 'Wednesday',
        'thursday': 'Thursday',
        'friday': 'Friday'
    }
    
    context = {
        'timetable': timetable,
        'timetable_grid': timetable_grid,
        'weekdays': weekdays,
        'day_names': day_names,
        'time_slots': time_slots,
        'total_periods': total_periods,
        'teachers_involved': teachers_involved,
        'teachers_count': teachers_involved.count(),
    }
    return render(request, 'staff_portal/timetable/view_timetable.html', context)


@user_passes_test(is_staff)
def edit_timetable_interactive(request, timetable_id):
    """Interactive timetable editor with inline editing"""
    timetable = get_object_or_404(Timetable, id=timetable_id)
    
    if request.method == 'POST':
        # Handle AJAX updates
        try:
            data = json.loads(request.body)
            action = data.get('action', 'update')
            
            if action == 'clear':
                # Handle clearing a period
                entry_id = data.get('entry_id')
                if entry_id:
                    try:
                        entry = TimetableEntry.objects.get(id=entry_id, timetable=timetable)
                        entry.subject = None
                        entry.teacher = None
                        entry.room_number = ''
                        entry.notes = ''
                        entry.save()
                        
                        return JsonResponse({
                            'success': True,
                            'message': 'Period cleared successfully!'
                        })
                    except TimetableEntry.DoesNotExist:
                        return JsonResponse({
                            'success': False,
                            'error': 'Entry not found'
                        })
                else:
                    return JsonResponse({
                        'success': False,
                        'error': 'Entry ID required for clear action'
                    })
            
            else:
                # Handle updating a period
                day = data.get('day')
                time_slot_id = data.get('time_slot_id')
                period_type = data.get('period_type', 'regular')
                subject_id = data.get('subject_id')
                teacher_id = data.get('teacher_id')
                activity_name = data.get('activity_name', '')
                activity_supervisor = data.get('activity_supervisor')
                room_number = data.get('room_number', '')
                
                # Get or create the timetable entry
                time_slot = get_object_or_404(TimeSlot, id=time_slot_id)
                
                # Prepare the data based on period type
                if period_type == 'activity':
                    # Special activity
                    defaults = {
                        'subject': None,
                        'teacher_id': activity_supervisor if activity_supervisor else None,
                        'room_number': room_number,
                        'notes': f'ACTIVITY: {activity_name}',
                    }
                else:
                    # Regular class
                    defaults = {
                        'subject_id': subject_id if subject_id else None,
                        'teacher_id': teacher_id if teacher_id else None,
                        'room_number': room_number,
                        'notes': '',
                    }
                
                entry, created = TimetableEntry.objects.get_or_create(
                    timetable=timetable,
                    day_of_week=day,
                    time_slot=time_slot,
                    defaults=defaults
                )
                
                if not created:
                    # Update existing entry
                    if period_type == 'activity':
                        entry.subject = None
                        entry.teacher_id = activity_supervisor if activity_supervisor else None
                        entry.notes = f'ACTIVITY: {activity_name}'
                    else:
                        entry.subject_id = subject_id if subject_id else None
                        entry.teacher_id = teacher_id if teacher_id else None
                        entry.notes = ''
                    
                    entry.room_number = room_number
                    entry.save()
                
                return JsonResponse({
                    'success': True,
                    'message': 'Timetable entry updated successfully!',
                    'entry_id': entry.id
                })
            
        except Exception as e:
            import traceback
            print(f"Error in edit_timetable_interactive: {str(e)}")
            print(traceback.format_exc())
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    # GET request - show the editor
    # Get all time slots
    time_slots = TimeSlot.objects.all().order_by('order')
    
    # Create timetable grid - ensure all entries exist
    weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
    
    # Create empty entries if they don't exist
    for day in weekdays:
        for time_slot in time_slots:
            TimetableEntry.objects.get_or_create(
                timetable=timetable,
                day_of_week=day,
                time_slot=time_slot,
                defaults={
                    'subject': None,
                    'teacher': None,
                    'room_number': '',
                    'notes': ''
                }
            )
    
    # Get all entries organized by day and time slot
    entries = TimetableEntry.objects.filter(timetable=timetable).select_related(
        'time_slot', 'subject', 'teacher'
    ).order_by('day_of_week', 'time_slot__order')
    
    # Create timetable grid structure
    timetable_grid = []
    for time_slot in time_slots:
        row = {
            'time_slot': time_slot,
            'periods': {}
        }
        for day in weekdays:
            entry = entries.filter(day_of_week=day, time_slot=time_slot).first()
            row['periods'][day] = entry
        timetable_grid.append(row)
    
    # Get subjects and teachers for dropdowns
    subjects = Subject.objects.all().order_by('name')
    teachers = User.objects.filter(role='teacher').order_by('name')
    
    # Day names for display
    day_names = {
        'monday': 'Monday',
        'tuesday': 'Tuesday', 
        'wednesday': 'Wednesday',
        'thursday': 'Thursday',
        'friday': 'Friday'
    }
    
    context = {
        'timetable': timetable,
        'timetable_grid': timetable_grid,
        'weekdays': weekdays,
        'day_names': day_names,
        'time_slots': time_slots,
        'subjects': subjects,
        'teachers': teachers,
    }
    return render(request, 'staff_portal/timetable/edit_timetable_interactive.html', context)


@user_passes_test(is_staff)
def edit_timetable_entries(request, timetable_id):
    """Edit timetable entries using bulk form"""
    timetable = get_object_or_404(Timetable, id=timetable_id)
    
    if request.method == 'POST':
        day_of_week = request.POST.get('day_of_week')
        if day_of_week:
            form = BulkTimetableEntryForm(request.POST, timetable=timetable)
            if form.is_valid():
                # Delete existing entries for this day
                TimetableEntry.objects.filter(
                    timetable=timetable,
                    day_of_week=day_of_week
                ).delete()
                
                # Create new entries
                time_slots = TimeSlot.objects.all().order_by('order')
                entries_created = 0
                
                for slot in time_slots:
                    if slot.is_break:
                        # Create break entry
                        TimetableEntry.objects.create(
                            timetable=timetable,
                            day_of_week=day_of_week,
                            time_slot=slot
                        )
                    else:
                        # Create teaching period entry
                        subject = form.cleaned_data.get(f'slot_{slot.id}_subject')
                        teacher = form.cleaned_data.get(f'slot_{slot.id}_teacher')
                        room = form.cleaned_data.get(f'slot_{slot.id}_room', '')
                        
                        TimetableEntry.objects.create(
                            timetable=timetable,
                            day_of_week=day_of_week,
                            time_slot=slot,
                            subject=subject,
                            teacher=teacher,
                            room_number=room
                        )
                        
                        if subject or teacher:
                            entries_created += 1
                
                messages.success(request, f'Successfully updated {entries_created} periods for {dict(Timetable.DAY_CHOICES)[day_of_week]}!')
                return redirect('staff_portal:edit_timetable_entries', timetable_id=timetable.id)
    
    # Get existing entries organized by day
    existing_entries = {}
    for day_code, day_name in Timetable.DAY_CHOICES:
        day_entries = TimetableEntry.objects.filter(
            timetable=timetable,
            day_of_week=day_code
        ).select_related('time_slot', 'subject', 'teacher')
        existing_entries[day_code] = {
            'name': day_name,
            'entries': {entry.time_slot.id: entry for entry in day_entries}
        }
    
    # Create forms for each day
    day_forms = {}
    for day_code, day_name in Timetable.DAY_CHOICES:
        initial_data = {'day_of_week': day_code}
        
        # Pre-populate with existing data
        if day_code in existing_entries:
            for slot_id, entry in existing_entries[day_code]['entries'].items():
                if not entry.time_slot.is_break:
                    initial_data[f'slot_{slot_id}_subject'] = entry.subject
                    initial_data[f'slot_{slot_id}_teacher'] = entry.teacher
                    initial_data[f'slot_{slot_id}_room'] = entry.room_number
        
        day_forms[day_code] = {
            'name': day_name,
            'form': BulkTimetableEntryForm(initial=initial_data, timetable=timetable)
        }
    
    time_slots = TimeSlot.objects.all().order_by('order')
    
    context = {
        'timetable': timetable,
        'day_forms': day_forms,
        'time_slots': time_slots,
        'existing_entries': existing_entries,
    }
    return render(request, 'staff_portal/timetable/edit_timetable_entries.html', context)


@user_passes_test(is_staff)
def delete_time_slot(request, slot_id):
    """Delete a time slot"""
    time_slot = get_object_or_404(TimeSlot, id=slot_id)
    
    if request.method == 'POST':
        # Count associated timetable entries
        entries_count = TimetableEntry.objects.filter(time_slot=time_slot).count()
        
        # Delete the time slot (this will cascade delete related entries)
        slot_name = time_slot.name
        time_slot.delete()
        
        messages.success(request, f'Time slot "{slot_name}" has been deleted successfully!')
        if entries_count > 0:
            messages.warning(request, f'{entries_count} timetable entries were also removed.')
        
        return redirect('staff_portal:manage_time_slots')
    
    # Count how many timetable entries use this time slot
    timetable_entries_count = TimetableEntry.objects.filter(time_slot=time_slot).count()
    
    context = {
        'time_slot': time_slot,
        'timetable_entries_count': timetable_entries_count,
    }
    return render(request, 'staff_portal/timetable/delete_time_slot.html', context)


@user_passes_test(is_staff)
def publish_timetable_view(request, timetable_id):
    """Publish timetable and notify teachers"""
    timetable = get_object_or_404(Timetable, id=timetable_id)
    
    if request.method == 'POST':
        # Publish the timetable
        notified_teachers = publish_timetable(timetable)
        
        if notified_teachers:
            # Check if it's a class teacher notification
            class_teacher = User.objects.filter(
                role='teacher',
                classes_assigned__icontains=timetable.student_class
            ).first()
            
            if class_teacher and len(notified_teachers) == 1 and notified_teachers[0] == class_teacher:
                messages.success(
                    request, 
                    f'Timetable "{timetable.name}" has been published and sent to the {timetable.student_class} class teacher: {class_teacher.get_full_name() or class_teacher.username}'
                )
            else:
                teacher_names = [teacher.get_full_name() or teacher.username for teacher in notified_teachers]
                messages.success(
                    request, 
                    f'Timetable "{timetable.name}" has been published and sent to {len(notified_teachers)} subject teachers: {", ".join(teacher_names)}'
                )
        else:
            messages.warning(
                request,
                f'Timetable "{timetable.name}" has been published, but no teachers were notified (no class teacher found and no subject teachers assigned).'
            )
        
        return redirect('staff_portal:manage_timetables')
    
    # GET request - show confirmation page
    # Get the class teacher who will be notified
    class_teacher = User.objects.filter(
        role='teacher',
        classes_assigned__icontains=timetable.student_class
    ).first()
    
    if not class_teacher:
        # Fallback to teachers assigned to periods
        assigned_teachers = User.objects.filter(
            role='teacher',
            timetableentry__timetable=timetable
        ).distinct()
        notification_type = 'subject_teachers'
    else:
        assigned_teachers = [class_teacher]
        notification_type = 'class_teacher'
    
    # Get timetable statistics
    total_periods = TimetableEntry.objects.filter(
        timetable=timetable,
        time_slot__is_break=False
    ).count()
    
    assigned_periods = TimetableEntry.objects.filter(
        timetable=timetable,
        time_slot__is_break=False,
        teacher__isnull=False
    ).count()
    
    context = {
        'timetable': timetable,
        'assigned_teachers': assigned_teachers,
        'total_periods': total_periods,
        'assigned_periods': assigned_periods,
        'completion_percentage': round((assigned_periods / total_periods * 100) if total_periods > 0 else 0, 1),
        'notification_type': notification_type,
        'class_teacher': class_teacher if notification_type == 'class_teacher' else None
    }
    
    return render(request, 'staff_portal/timetable/publish_timetable.html', context)


@user_passes_test(is_staff)
def delete_timetable(request, timetable_id):
    """Delete a timetable"""
    timetable = get_object_or_404(Timetable, id=timetable_id)
    
    if request.method == 'POST':
        timetable_name = timetable.name
        timetable.delete()
        messages.success(request, f'Timetable "{timetable_name}" has been deleted successfully!')
        return redirect('staff_portal:manage_timetables')
    
    # Get statistics
    entries_count = timetable.timetable_entries.count()
    teachers_count = timetable.get_teachers_involved().count()
    
    context = {
        'timetable': timetable,
        'entries_count': entries_count,
        'teachers_count': teachers_count,
    }
    return render(request, 'staff_portal/timetable/delete_timetable.html', context)


# Timetable Notification Views
@user_passes_test(is_staff)
def send_timetable_notification(request, timetable_id):
    """Send notification to teachers about timetable"""
    timetable = get_object_or_404(Timetable, id=timetable_id)
    
    if request.method == 'POST':
        form = TimetableNotificationForm(request.POST)
        if form.is_valid():
            notification = form.save(commit=False)
            notification.timetable = timetable
            notification.sent_by = request.user
            notification.save()
            
            # Create notification reads for all involved teachers
            teachers = timetable.get_teachers_involved()
            notification_reads = []
            
            for teacher in teachers:
                notification_reads.append(
                    TimetableNotificationRead(
                        notification=notification,
                        teacher=teacher
                    )
                )
            
            TimetableNotificationRead.objects.bulk_create(notification_reads)
            
            messages.success(request, f'Notification "{notification.title}" sent to {teachers.count()} teachers!')
            return redirect('staff_portal:view_timetable', timetable_id=timetable.id)
    else:
        # Pre-populate form based on notification type
        initial_data = {}
        if request.GET.get('type') == 'new_timetable':
            initial_data = {
                'notification_type': 'new_timetable',
                'title': f'New Timetable: {timetable.name}',
                'message': f'A new timetable "{timetable.name}" has been created for {timetable.student_class}. Please review your assigned periods.'
            }
        
        form = TimetableNotificationForm(initial=initial_data)
    
    teachers = timetable.get_teachers_involved()
    
    context = {
        'form': form,
        'timetable': timetable,
        'teachers': teachers,
        'teachers_count': teachers.count(),
    }
    return render(request, 'staff_portal/timetable/send_notification.html', context)


@user_passes_test(is_staff)
def timetable_notifications(request):
    """View all timetable notifications"""
    notifications = TimetableNotification.objects.all().select_related(
        'timetable', 'sent_by'
    ).prefetch_related('notification_reads')
    
    # Add read statistics
    for notification in notifications:
        total_recipients = notification.notification_reads.count()
        read_count = notification.notification_reads.filter(is_read=True).count()
        notification.read_percentage = (read_count / total_recipients * 100) if total_recipients > 0 else 0
        notification.total_recipients = total_recipients
        notification.read_count = read_count
        notification.unread_count = total_recipients - read_count
    
    # Pagination
    paginator = Paginator(notifications, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'total_notifications': notifications.count(),
    }
    return render(request, 'staff_portal/timetable/notifications.html', context)


# AJAX Views
@user_passes_test(is_staff)
def toggle_timetable_status(request, timetable_id):
    """Toggle timetable active status"""
    if request.method == 'POST':
        timetable = get_object_or_404(Timetable, id=timetable_id)
        timetable.is_active = not timetable.is_active
        timetable.save()
        
        status = "activated" if timetable.is_active else "deactivated"
        messages.success(request, f'Timetable "{timetable.name}" has been {status}!')
        
        return JsonResponse({
            'success': True,
            'is_active': timetable.is_active,
            'message': f'Timetable {status} successfully!'
        })
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@user_passes_test(is_staff)
def create_standard_schedule(request):
    """Create a standard school day schedule with common time slots"""
    if request.method == 'POST':
        try:
            # Check if time slots already exist
            if TimeSlot.objects.exists():
                return JsonResponse({
                    'success': False,
                    'message': 'Time slots already exist. Please delete existing slots first.'
                })
            
            # Standard time slots for a typical school day
            standard_slots = [
                {'name': 'Assembly', 'start_time': '07:30', 'end_time': '08:00', 'is_break': True, 'order': 1},
                {'name': 'Period 1', 'start_time': '08:00', 'end_time': '08:40', 'is_break': False, 'order': 2},
                {'name': 'Period 2', 'start_time': '08:40', 'end_time': '09:20', 'is_break': False, 'order': 3},
                {'name': 'Period 3', 'start_time': '09:20', 'end_time': '10:00', 'is_break': False, 'order': 4},
                {'name': 'Morning Break', 'start_time': '10:00', 'end_time': '10:20', 'is_break': True, 'order': 5},
                {'name': 'Period 4', 'start_time': '10:20', 'end_time': '11:00', 'is_break': False, 'order': 6},
                {'name': 'Period 5', 'start_time': '11:00', 'end_time': '11:40', 'is_break': False, 'order': 7},
                {'name': 'Period 6', 'start_time': '11:40', 'end_time': '12:20', 'is_break': False, 'order': 8},
                {'name': 'Lunch Break', 'start_time': '12:20', 'end_time': '13:00', 'is_break': True, 'order': 9},
                {'name': 'Period 7', 'start_time': '13:00', 'end_time': '13:40', 'is_break': False, 'order': 10},
                {'name': 'Period 8', 'start_time': '13:40', 'end_time': '14:20', 'is_break': False, 'order': 11},
            ]
            
            # Create time slots
            created_slots = []
            for slot_data in standard_slots:
                time_slot = TimeSlot.objects.create(**slot_data)
                created_slots.append(time_slot)
            
            return JsonResponse({
                'success': True,
                'message': f'Successfully created {len(created_slots)} standard time slots!'
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error creating standard schedule: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@user_passes_test(is_staff)
def get_teacher_subjects(request):
    """Get subjects taught by a specific teacher (AJAX)"""
    teacher_id = request.GET.get('teacher_id')
    if teacher_id:
        try:
            teacher = User.objects.get(id=teacher_id, role='teacher')
            subjects = teacher.subjects_taught.all().values('id', 'name')
            return JsonResponse({
                'success': True,
                'subjects': list(subjects)
            })
        except User.DoesNotExist:
            pass
    
    return JsonResponse({'success': False, 'subjects': []})


@user_passes_test(is_staff)
def get_teachers_for_subject(request, subject_id):
    """Get teachers who can teach a specific subject (AJAX)"""
    try:
        subject = Subject.objects.get(id=subject_id)
        teachers = User.objects.filter(
            role='teacher',
            subjects_taught=subject
        ).values('id', 'first_name', 'last_name')
        
        # Format teacher names
        teacher_list = []
        for teacher in teachers:
            full_name = f"{teacher['first_name']} {teacher['last_name']}".strip()
            teacher_list.append({
                'id': teacher['id'],
                'name': full_name or 'Unknown Teacher'
            })
        
        return JsonResponse({
            'success': True,
            'teachers': teacher_list
        })
    except Subject.DoesNotExist:
        return JsonResponse({'success': False, 'teachers': []})

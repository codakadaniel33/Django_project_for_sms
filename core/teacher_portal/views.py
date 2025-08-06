from django.shortcuts import render, redirect, get_object_or_404, reverse
from django.utils.http import urlencode
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.forms import modelformset_factory
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.utils import timezone
import json
from academics.models import User, Student, Subject, Marks, ExamType, AcademicYear, MarkSubmission, Message, MessageRead, MessageReply, AdminReply, Timetable, TimetableNotification, TimetableNotificationRead
from .forms import TeacherRegistrationForm, LoginForm, MarksForm, TeacherProfileForm
from django.db.models import Count, Avg, Q, Max, Min
from datetime import datetime, timedelta

def get_teacher_analytics(teacher, academic_year):
    """Get analytics data for teacher's approved submissions in the current academic year"""
    
    # Get only approved submissions for this teacher and academic year
    approved_submissions = MarkSubmission.objects.filter(
        teacher=teacher,
        academic_year=academic_year,
        is_approved=True
    )
    
    # Get approved marks data - only marks that correspond to approved submissions
    approved_marks_ids = []
    
    for submission in approved_submissions:
        submission_marks = Marks.objects.filter(
            teacher=teacher,
            academic_year=academic_year,
            subject=submission.subject,
            exam_type=submission.exam_type,
            student__student_class=submission.student_class
        ).values_list('id', flat=True)
        approved_marks_ids.extend(submission_marks)
    
    # Get the final queryset using the collected IDs
    approved_marks = Marks.objects.filter(id__in=approved_marks_ids)
    
    # Basic statistics
    total_approved_submissions = approved_submissions.count()
    total_students_assessed = approved_marks.values('student').distinct().count()
    total_marks_entries = approved_marks.count()
    
    # Submission status by subject
    subject_stats = []
    for subject in teacher.subjects_taught.all():
        subject_submissions = approved_submissions.filter(subject=subject)
        subject_marks = approved_marks.filter(subject=subject)
        
        # Calculate average performance for this subject
        avg_marks = subject_marks.aggregate(avg=Avg('marks_obtained'))['avg'] or 0
        # Calculate average percentage manually since there's no percentage field
        total_marks_sum = 0
        percentage_sum = 0
        count = 0
        for mark in subject_marks:
            if mark.marks_obtained is not None and mark.total_marks:
                percentage = (mark.marks_obtained / mark.total_marks) * 100
                percentage_sum += percentage
                count += 1
        avg_percentage = percentage_sum / count if count > 0 else 0
        
        # Grade distribution
        grade_distribution = {
            'A': subject_marks.filter(grade='A').count(),
            'B': subject_marks.filter(grade='B').count(),
            'C': subject_marks.filter(grade='C').count(),
            'D': subject_marks.filter(grade='D').count(),
            'F': subject_marks.filter(grade='F').count(),
        }
        
        # Pass/Fail rates
        total_subject_marks = subject_marks.count()
        pass_count = subject_marks.filter(grade__in=['A', 'B', 'C', 'D']).count()
        fail_count = subject_marks.filter(grade='F').count()
        
        pass_rate = (pass_count / total_subject_marks * 100) if total_subject_marks > 0 else 0
        fail_rate = (fail_count / total_subject_marks * 100) if total_subject_marks > 0 else 0
        
        subject_stats.append({
            'subject': subject,
            'approved_submissions': subject_submissions.count(),
            'total_marks_entries': subject_marks.count(),
            'students_assessed': subject_marks.values('student').distinct().count(),
            'avg_marks': round(avg_marks, 2),
            'avg_percentage': round(avg_percentage, 2),
            'grade_distribution': grade_distribution,
            'pass_rate': round(pass_rate, 2),
            'fail_rate': round(fail_rate, 2),
        })
    
    # Class performance analysis
    class_stats = []
    assigned_classes = [c.strip() for c in teacher.classes_assigned.split(',') if c.strip()]
    
    for class_name in assigned_classes:
        class_submissions = approved_submissions.filter(student_class=class_name)
        class_marks = approved_marks.filter(student__student_class=class_name)
        
        if class_marks.exists():
            # Calculate average performance manually
            percentage_sum = 0
            count = 0
            performers_data = []
            
            for mark in class_marks:
                if mark.marks_obtained is not None and mark.total_marks:
                    percentage = (mark.marks_obtained / mark.total_marks) * 100
                    percentage_sum += percentage
                    count += 1
                    performers_data.append({
                        'mark': mark,
                        'percentage': percentage
                    })
            
            avg_performance = percentage_sum / count if count > 0 else 0
            
            # Top and bottom performers
            if performers_data:
                performers_data.sort(key=lambda x: x['percentage'], reverse=True)
                top_performer_data = performers_data[0]
                bottom_performer_data = performers_data[-1]
                top_performer = top_performer_data['mark']
                bottom_performer = bottom_performer_data['mark']
                top_percentage = top_performer_data['percentage']
                bottom_percentage = bottom_performer_data['percentage']
            else:
                top_performer = None
                bottom_performer = None
                top_percentage = 0
                bottom_percentage = 0
            
            class_stats.append({
                'class_name': class_name,
                'approved_submissions': class_submissions.count(),
                'students_assessed': class_marks.values('student').distinct().count(),
                'avg_performance': round(avg_performance, 2),
                'top_performer': {
                    'student': top_performer.student.name if top_performer else None,
                    'percentage': round(top_percentage, 2) if top_performer else 0,
                    'subject': top_performer.subject.name if top_performer else None,
                } if top_performer else None,
                'bottom_performer': {
                    'student': bottom_performer.student.name if bottom_performer else None,
                    'percentage': round(bottom_percentage, 2) if bottom_performer else 0,
                    'subject': bottom_performer.subject.name if bottom_performer else None,
                } if bottom_performer else None,
            })
    
    # Recent activity (last 30 days)
    thirty_days_ago = datetime.now() - timedelta(days=30)
    recent_approvals = approved_submissions.filter(approved_at__gte=thirty_days_ago).count()
    
    # Overall grade distribution across all subjects
    overall_grade_distribution = {
        'A': approved_marks.filter(grade='A').count(),
        'B': approved_marks.filter(grade='B').count(),
        'C': approved_marks.filter(grade='C').count(),
        'D': approved_marks.filter(grade='D').count(),
        'F': approved_marks.filter(grade='F').count(),
    }
    
    # Overall pass/fail rates
    total_approved_marks = approved_marks.count()
    overall_pass_count = approved_marks.filter(grade__in=['A', 'B', 'C', 'D']).count()
    overall_fail_count = approved_marks.filter(grade='F').count()
    
    overall_pass_rate = (overall_pass_count / total_approved_marks * 100) if total_approved_marks > 0 else 0
    overall_fail_rate = (overall_fail_count / total_approved_marks * 100) if total_approved_marks > 0 else 0
    
    # Exam type performance
    exam_type_stats = []
    for exam_type in ExamType.objects.all():
        exam_submissions = approved_submissions.filter(exam_type=exam_type)
        exam_marks = approved_marks.filter(exam_type=exam_type)
        
        if exam_marks.exists():
            # Calculate average performance manually
            percentage_sum = 0
            count = 0
            for mark in exam_marks:
                if mark.marks_obtained is not None and mark.total_marks:
                    percentage = (mark.marks_obtained / mark.total_marks) * 100
                    percentage_sum += percentage
                    count += 1
            avg_performance = percentage_sum / count if count > 0 else 0
            
            exam_type_stats.append({
                'exam_type': exam_type.name,
                'approved_submissions': exam_submissions.count(),
                'students_assessed': exam_marks.values('student').distinct().count(),
                'avg_performance': round(avg_performance, 2),
            })
    
    return {
        'has_approved_data': total_approved_submissions > 0,
        'summary': {
            'total_approved_submissions': total_approved_submissions,
            'total_students_assessed': total_students_assessed,
            'total_marks_entries': total_marks_entries,
            'recent_approvals': recent_approvals,
            'overall_pass_rate': round(overall_pass_rate, 2),
            'overall_fail_rate': round(overall_fail_rate, 2),
        },
        'subject_stats': subject_stats,
        'class_stats': class_stats,
        'exam_type_stats': exam_type_stats,
        'overall_grade_distribution': overall_grade_distribution,
    }

def teacher_register(request):
    if request.method == 'POST':
        form = TeacherRegistrationForm(request.POST)
        if form.is_valid():
            teacher = form.save()
            messages.success(request, f'Teacher account for "{teacher.name}" has been successfully created! You can now log in.')
            return redirect('teacher_portal:login')
    else:
        form = TeacherRegistrationForm()
    return render(request, 'teacher_portal/register.html', {'form': form})

def teacher_login(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = authenticate(request, username=email, password=password)
            if user is not None and user.role == 'teacher':
                login(request, user)
                messages.success(request, f'Welcome back, {user.name}! You have successfully logged in to the Teacher Portal.')
                return redirect('teacher_portal:dashboard')
            else:
                form.add_error(None, 'Invalid credentials or you do not have permission to access this page.')
    else:
        form = LoginForm()
    return render(request, 'teacher_portal/login.html', {'form': form})

@login_required
def teacher_logout(request):
    logout(request)
    return redirect('teacher_portal:login')

@login_required
def dashboard(request):
    teacher = request.user
    subjects = teacher.subjects_taught.all()
    assigned_classes_str = teacher.classes_assigned
    classes = [c.strip() for c in assigned_classes_str.split(',') if c.strip()]
    
    # Get current academic year
    current_academic_year = AcademicYear.objects.filter(is_current=True).first()
    if not current_academic_year:
        current_academic_year = AcademicYear.objects.first()

    assigned_classes = {}
    for class_name in classes:
        assigned_classes[class_name] = subjects

    # Analytics data for approved submissions only
    analytics_data = get_teacher_analytics(teacher, current_academic_year)
    
    # Get recent timetable notifications
    recent_notification_reads = TimetableNotificationRead.objects.filter(
        teacher=teacher,
        created_at__gte=timezone.now() - timedelta(days=7)
    ).select_related('notification').order_by('-created_at')[:5]
    
    recent_timetable_notifications = [read.notification for read in recent_notification_reads]
    
    # Get assigned timetables
    assigned_timetables = Timetable.objects.filter(
        timetable_entries__teacher=teacher,
        is_active=True
    ).distinct().select_related('academic_year')[:3]

    context = {
        'assigned_classes': assigned_classes,
        'current_academic_year': current_academic_year,
        'analytics': analytics_data,
        'recent_timetable_notifications': recent_timetable_notifications,
        'assigned_timetables': assigned_timetables,
    }
    return render(request, 'teacher_portal/dashboard.html', context)

@login_required
def enter_marks(request, class_name, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    exam_types = ExamType.objects.all()
    
    # Get current academic year
    current_academic_year = AcademicYear.objects.filter(is_current=True).first()
    if not current_academic_year:
        current_academic_year = AcademicYear.objects.first()
    
    # Unique session key for this specific marks entry task
    session_key = f'marks_entry_{class_name}_{subject_id}'

    # Handle final submission of all marks
    if request.method == 'POST' and 'submit_all' in request.POST:
        marks_to_submit = request.session.get(session_key, [])
        exam_type_id = request.POST.get('exam_type')
        exam_type = get_object_or_404(ExamType, id=exam_type_id)

        # Check if teacher already submitted marks for this combination
        existing_submission = MarkSubmission.objects.filter(
            teacher=request.user,
            subject=subject,
            exam_type=exam_type,
            student_class=class_name,
            academic_year=current_academic_year
        ).first()
        
        if existing_submission and not existing_submission.can_resubmit:
            context = {
                'subject': subject,
                'class_name': class_name,
                'exam_types': exam_types,
                'pending_marks': request.session.get(session_key, []),
                'submission_blocked': True,
                'existing_submission': existing_submission
            }
            return render(request, 'teacher_portal/enter_marks.html', context)
            
        for mark_data in marks_to_submit:
            student = get_object_or_404(Student, id=mark_data['student_id'])
            Marks.objects.update_or_create(
                student=student,
                subject=subject,
                exam_type=exam_type,
                academic_year=current_academic_year,
                defaults={
                    'marks_obtained': mark_data['marks_obtained'],
                    'total_marks': mark_data['total_marks'],
                    'teacher': request.user
                    # remark will be auto-filled based on grade in model's save() method
                }
            )
        
        # Create or update submission record
        MarkSubmission.objects.update_or_create(
            teacher=request.user,
            subject=subject,
            exam_type=exam_type,
            student_class=class_name,
            academic_year=current_academic_year,
            defaults={
                'can_resubmit': False  # Reset resubmit permission after submission
            }
        )
        
        # Clear the session after successful submission
        if session_key in request.session:
            del request.session[session_key]
        
        # Add success message
        messages.success(request, f'Successfully submitted {len(marks_to_submit)} marks for {subject.name} - {exam_type.name} in class {class_name}!')
        return redirect('teacher_portal:enter_marks', class_name=class_name, subject_id=subject.id)

    # Check for existing submissions for each exam type
    submissions = MarkSubmission.objects.filter(
        teacher=request.user,
        subject=subject,
        student_class=class_name,
        academic_year=current_academic_year
    )
    
    submitted_exam_types = list(submissions.values_list('exam_type_id', flat=True))
    resubmittable_exam_types = list(submissions.filter(can_resubmit=True).values_list('exam_type_id', flat=True))
    
    context = {
        'subject': subject,
        'class_name': class_name,
        'exam_types': exam_types,
        'pending_marks': request.session.get(session_key, []),
        'submitted_exam_types': submitted_exam_types,
        'resubmittable_exam_types': resubmittable_exam_types,
        'current_academic_year': current_academic_year
    }

    selected_exam_type_id = request.GET.get('exam_type')
    admission_number = request.GET.get('admission_number')
    student = None

    if selected_exam_type_id and admission_number:
        try:
            student = Student.objects.get(admission_number=admission_number, student_class=class_name)
            context['student'] = student
        except Student.DoesNotExist:
            context['error'] = f"Student with admission number {admission_number} not found in {class_name}."

    # Handle AJAX requests for direct mark saving
    if request.method == 'POST' and (request.headers.get('X-CSRFToken') or ('student_id' in request.POST and 'exam_type_id' in request.POST)):
        try:
            student_id = request.POST.get('student_id')
            exam_type_id = request.POST.get('exam_type_id')
            marks_obtained_str = request.POST.get('marks_obtained')
            total_marks_str = request.POST.get('total_marks')
            
            # Validate input data
            if not all([student_id, exam_type_id, marks_obtained_str, total_marks_str]):
                return JsonResponse({'success': False, 'error': 'Missing required fields'})
            
            try:
                marks_obtained = int(marks_obtained_str)
                total_marks = int(total_marks_str)
            except ValueError:
                return JsonResponse({'success': False, 'error': 'Invalid marks values'})
            
            # Validate marks range
            if marks_obtained < 0 or total_marks <= 0 or marks_obtained > total_marks:
                return JsonResponse({'success': False, 'error': 'Invalid marks range'})
            
            # Get student and exam type
            try:
                ajax_student = Student.objects.get(id=student_id, student_class=class_name)
            except Student.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Student not found'})
            
            try:
                exam_type = ExamType.objects.get(id=exam_type_id)
            except ExamType.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Exam type not found'})
            
            # Check submission permissions
            existing_submission = MarkSubmission.objects.filter(
                teacher=request.user,
                subject=subject,
                exam_type=exam_type,
                student_class=class_name,
                academic_year=current_academic_year
            ).first()
            
            if existing_submission and not existing_submission.can_resubmit:
                return JsonResponse({'success': False, 'error': 'Submission blocked. Contact administrator for resubmission permission.'})
            
            # Create or update the mark
            mark, created = Marks.objects.update_or_create(
                student=ajax_student,
                subject=subject,
                exam_type=exam_type,
                academic_year=current_academic_year,
                defaults={
                    'marks_obtained': marks_obtained,
                    'total_marks': total_marks,
                    'teacher': request.user
                }
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Marks saved successfully',
                'mark': {
                    'marks_obtained': mark.marks_obtained,
                    'total_marks': mark.total_marks,
                    'grade': mark.grade
                }
            })
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"AJAX Error: {error_details}")  # For debugging
            return JsonResponse({'success': False, 'error': f'Server error: {str(e)}'})
    
    # Handle adding a single student's marks to the session
    if request.method == 'POST' and student:
        form = MarksForm(request.POST)
        if form.is_valid():
            # Calculate grade without saving the model instance
            temp_mark = Marks(
                marks_obtained=form.cleaned_data['marks_obtained'],
                total_marks=form.cleaned_data['total_marks']
            )
            grade = temp_mark.calculate_grade()

            pending_marks = request.session.get(session_key, [])
            # Prevent duplicate students in the pending list
            pending_marks = [m for m in pending_marks if m['student_id'] != student.id]
            
            pending_marks.append({
                'student_id': student.id,
                'student_name': student.get_full_name(),
                'marks_obtained': form.cleaned_data['marks_obtained'],
                'total_marks': form.cleaned_data['total_marks'],
                'grade': grade
                # remark will be auto-generated based on grade
            })
            request.session[session_key] = pending_marks
            # Redirect to clear the form and show the updated pending list
            return redirect(request.path + f'?exam_type={selected_exam_type_id}')

    # Prepare form for a found student
    if student:
        form = MarksForm(initial={
            'student_name': student.get_full_name(),
            'total_marks': 100
        })
        context['form'] = form

    context['selected_exam_type_id'] = selected_exam_type_id
    context['admission_number'] = admission_number

    return render(request, 'teacher_portal/enter_marks.html', context)

@login_required
def delete_pending_mark(request, class_name, subject_id, student_id):
    session_key = f'marks_entry_{class_name}_{subject_id}'
    pending_marks = request.session.get(session_key, [])
    
    # Filter out the mark to be deleted
    updated_pending_marks = [mark for mark in pending_marks if mark.get('student_id') != student_id]
    
    request.session[session_key] = updated_pending_marks
    
    return redirect('teacher_portal:enter_marks', class_name=class_name, subject_id=subject_id)

@login_required
def edit_pending_mark(request, class_name, subject_id, student_id):
    session_key = f'marks_entry_{class_name}_{subject_id}'
    pending_marks = request.session.get(session_key, [])
    
    mark_to_edit = None
    for mark in pending_marks:
        if mark.get('student_id') == student_id:
            mark_to_edit = mark
            break

    if mark_to_edit:
        # Remove the mark from the pending list
        updated_pending_marks = [m for m in pending_marks if m.get('student_id') != student_id]
        request.session[session_key] = updated_pending_marks

        # Get student admission number to pre-fill the form
        student = get_object_or_404(Student, id=student_id)
        admission_number = student.admission_number
        
        # Redirect back to the enter_marks page with the student's admission number
        # This will pre-fill the search form, allowing the user to edit the marks
        base_url = reverse('teacher_portal:enter_marks', args=[class_name, subject_id])
        query_params = urlencode({'admission_number': admission_number})
        return redirect(f'{base_url}?{query_params}')

    return redirect('teacher_portal:enter_marks', class_name=class_name, subject_id=subject_id)

@login_required
def profile(request):
    if request.method == 'POST':
        form = TeacherProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been successfully updated!')
            return redirect('teacher_portal:profile')
    else:
        form = TeacherProfileForm(instance=request.user)
    
    return render(request, 'teacher_portal/profile.html', {'form': form})

@login_required
def edit_pending_mark(request, class_name, subject_id, student_id):
    """Edit a pending mark in the session before final submission"""
    subject = get_object_or_404(Subject, id=subject_id)
    student = get_object_or_404(Student, id=student_id)
    
    # Session key for this specific marks entry task
    session_key = f'marks_entry_{class_name}_{subject_id}'
    pending_marks = request.session.get(session_key, [])
    
    # Find the mark to edit
    mark_to_edit = None
    mark_index = None
    for i, mark in enumerate(pending_marks):
        if mark['student_id'] == student_id:
            mark_to_edit = mark
            mark_index = i
            break
    
    if not mark_to_edit:
        return redirect('teacher_portal:enter_marks', class_name=class_name, subject_id=subject_id)
    
    if request.method == 'POST':
        form = MarkForm(request.POST)
        if form.is_valid():
            # Calculate grade for display
            marks_obtained = form.cleaned_data['marks_obtained']
            total_marks = form.cleaned_data['total_marks']
            percentage = (marks_obtained / total_marks) * 100
            if 80 <= percentage <= 100:
                grade = 'A'
            elif 65 <= percentage < 80:
                grade = 'B'
            elif 45 <= percentage < 65:
                grade = 'C'
            elif 30 <= percentage < 45:
                grade = 'D'
            else:
                grade = 'F'
            
            # Update the mark in session
            pending_marks[mark_index] = {
                'student_id': student.id,
                'student_name': student.get_full_name(),
                'marks_obtained': marks_obtained,
                'total_marks': total_marks,
                'grade': grade
            }
            request.session[session_key] = pending_marks
            return redirect('teacher_portal:enter_marks', class_name=class_name, subject_id=subject_id)
    else:
        # Pre-populate form with existing data
        form = MarkForm(initial={
            'marks_obtained': mark_to_edit['marks_obtained'],
            'total_marks': mark_to_edit['total_marks'],
        })
    
    context = {
        'form': form,
        'student': student,
        'subject': subject,
        'class_name': class_name,
        'mark_to_edit': mark_to_edit,
    }
    
    return render(request, 'teacher_portal/edit_pending_mark.html', context)

@login_required
def class_student_list(request, class_name, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    
    # Ensure teacher is associated with this subject (auto-assign if not)
    if request.user.role == 'teacher' and not request.user.subjects_taught.filter(id=subject_id).exists():
        request.user.subjects_taught.add(subject)
    
    # Get current academic year
    current_academic_year = AcademicYear.objects.filter(is_current=True).first()
    if not current_academic_year:
        current_academic_year = AcademicYear.objects.first()
    
    # Get all students in the class
    students = Student.objects.filter(student_class=class_name).order_by('name')
    
    # Get all exam types
    exam_types = ExamType.objects.all()
    
    # Handle POST request for batch submission
    if request.method == 'POST':
        print("\n" + "="*50)
        print(f"POST REQUEST DEBUG: Form submitted by {request.user.name} ({request.user.email})")
        print(f"Request method: {request.method}")
        print(f"Content type: {request.content_type}")
        print(f"POST data keys: {list(request.POST.keys())}")
        print(f"POST data: {dict(request.POST)}")
        
        exam_type_id = request.POST.get('exam_type_id')
        print(f"Exam type ID from form: {exam_type_id}")
        print(f"Exam type ID type: {type(exam_type_id)}")
        
        if not exam_type_id:
            print("ERROR: No exam type ID provided")
            messages.error(request, 'Please select an exam type.')
            return redirect('teacher_portal:class_student_list', class_name=class_name, subject_id=subject_id)
        
        exam_type = get_object_or_404(ExamType, id=exam_type_id)
        
        # Check if submission is allowed - get fresh submission data
        existing_submission = MarkSubmission.objects.filter(
            teacher=request.user,
            subject=subject,
            exam_type=exam_type,
            student_class=class_name,
            academic_year=current_academic_year
        ).first()
        if existing_submission and not existing_submission.can_resubmit:
            messages.error(request, f'Marks for {exam_type.name} have already been submitted and cannot be resubmitted.')
            return redirect('teacher_portal:class_student_list', class_name=class_name, subject_id=subject_id)
        
        # Process marks for each student
        marks_saved = 0
        errors = []
        
        print(f"Processing marks for {students.count()} students")
        
        for student in students:
            marks_obtained = request.POST.get(f'marks_{student.id}')
            total_marks = request.POST.get(f'total_marks_{student.id}')
            is_present = request.POST.get(f'present_{student.id}') == 'present'
            
            # Skip if student is not present or no marks entered
            if not is_present or not marks_obtained or marks_obtained.strip() == '':
                continue
            
            try:
                marks_obtained = float(marks_obtained)
                total_marks = float(total_marks) if total_marks else 100
                
                # Validate marks
                if marks_obtained < 0 or marks_obtained > total_marks:
                    errors.append(f'{student.name}: Invalid marks ({marks_obtained}/{total_marks})')
                    continue
                
                # Calculate grade
                percentage = (marks_obtained / total_marks) * 100
                if percentage >= 90:
                    grade = 'A+'
                elif percentage >= 80:
                    grade = 'A'
                elif percentage >= 70:
                    grade = 'B+'
                elif percentage >= 60:
                    grade = 'B'
                elif percentage >= 50:
                    grade = 'C+'
                elif percentage >= 40:
                    grade = 'C'
                elif percentage >= 30:
                    grade = 'D'
                else:
                    grade = 'F'
                
                # Create or update mark
                mark, created = Marks.objects.update_or_create(
                    student=student,
                    subject=subject,
                    exam_type=exam_type,
                    academic_year=current_academic_year,
                    defaults={
                        'marks_obtained': marks_obtained,
                        'total_marks': total_marks,
                        'grade': grade,
                        'teacher': request.user
                    }
                )
                marks_saved += 1
                
            except (ValueError, TypeError):
                errors.append(f'{student.name}: Invalid marks format')
                continue
        
        if errors:
            for error in errors:
                messages.error(request, error)
        
        if marks_saved > 0:
            try:
                print(f"SUBMISSION DEBUG: Starting submission creation...")
                print(f"Teacher: {request.user.name} (ID: {request.user.id}, Email: {request.user.email})")
                print(f"Subject: {subject.name} (ID: {subject.id})")
                print(f"Exam Type: {exam_type.name} (ID: {exam_type.id})")
                print(f"Class: {class_name}")
                print(f"Academic Year: {current_academic_year.year} (ID: {current_academic_year.id})")
                
                # Create or update submission record with explicit transaction
                from django.db import transaction
                with transaction.atomic():
                    # First, check if a submission already exists
                    existing_submission = MarkSubmission.objects.filter(
                        teacher=request.user,
                        subject=subject,
                        exam_type=exam_type,
                        student_class=class_name,
                        academic_year=current_academic_year
                    ).first()
                    
                    if existing_submission:
                        # Update existing submission
                        existing_submission.submitted_at = timezone.now()
                        # Only reset approval status if this is a resubmission
                        if existing_submission.can_resubmit:
                            existing_submission.is_approved = False
                            existing_submission.approved_by = None
                            existing_submission.approved_at = None
                            existing_submission.can_resubmit = False
                        existing_submission.save()
                        submission = existing_submission
                        created = False
                    else:
                        # Create new submission
                        submission = MarkSubmission.objects.create(
                            teacher=request.user,
                            subject=subject,
                            exam_type=exam_type,
                            student_class=class_name,
                            academic_year=current_academic_year,
                            submitted_at=timezone.now(),
                            is_approved=False,
                            can_resubmit=False,
                            approved_by=None,
                            approved_at=None
                        )
                        created = True
                    
                    print(f"SUBMISSION DEBUG: {'Created' if created else 'Updated'} submission ID {submission.id}")
                    print(f"Submission saved successfully in transaction")
                
                # Verify submission was saved after transaction
                verify_submission = MarkSubmission.objects.filter(
                    teacher=request.user,
                    subject=subject,
                    exam_type=exam_type,
                    student_class=class_name,
                    academic_year=current_academic_year
                ).first()
                
                print(f"Verification: Submission exists in DB: {verify_submission is not None}")
                if verify_submission:
                    print(f"Verification: Submission ID {verify_submission.id}, Submitted at: {verify_submission.submitted_at}")
                else:
                    print("ERROR: Submission not found in database after creation!")
                
                # Double check total submissions count
                total_submissions = MarkSubmission.objects.count()
                print(f"Total submissions in database: {total_submissions}")
                
                action = 'resubmitted' if existing_submission else 'submitted'
                messages.success(request, f'Successfully {action} marks for {marks_saved} students in {exam_type.name}. Submission is pending admin approval.')
                
            except Exception as e:
                print(f"ERROR creating submission: {str(e)}")
                print(f"Exception type: {type(e).__name__}")
                import traceback
                print(f"Traceback: {traceback.format_exc()}")
                messages.error(request, f'Error creating submission: {str(e)}')
        else:
            messages.warning(request, 'No marks were saved. Please ensure students are marked as present and have valid marks.')
        
        # Redirect with exam_type parameter to maintain state
        return redirect(f'{reverse("teacher_portal:class_student_list", kwargs={"class_name": class_name, "subject_id": subject_id})}?submitted_exam_type={exam_type.id}')
    
    # Check for existing submissions for this subject and class (fresh data after POST)
    submissions = MarkSubmission.objects.filter(
        teacher=request.user,
        subject=subject,
        student_class=class_name,
        academic_year=current_academic_year
    )
    
    submitted_exam_types = list(submissions.values_list('exam_type_id', flat=True))
    resubmittable_exam_types = list(submissions.filter(can_resubmit=True).values_list('exam_type_id', flat=True))
    
    # Get existing marks for all students in this class and subject
    existing_marks = {}
    submission_status = {}
    
    if students:
        marks = Marks.objects.filter(
            student__in=students,
            subject=subject,
            academic_year=current_academic_year
        ).select_related('student', 'exam_type')
        
        # Organize existing marks by exam type and student
        for exam_type in exam_types:
            existing_marks[str(exam_type.id)] = {}
            submission = submissions.filter(exam_type=exam_type).first()
            submission_status[str(exam_type.id)] = {
                'submitted': submission is not None,
                'can_resubmit': submission.can_resubmit if submission else False,
                'is_approved': submission.is_approved if submission else False
            }
            
            for mark in marks.filter(exam_type=exam_type):
                existing_marks[str(exam_type.id)][str(mark.student.id)] = {
                    'marks_obtained': mark.marks_obtained,
                    'total_marks': mark.total_marks,
                    'grade': mark.grade
                }
    
    context = {
        'subject': subject,
        'class_name': class_name,
        'students': students,
        'exam_types': exam_types,
        'current_academic_year': current_academic_year,
        'submitted_exam_types': submitted_exam_types,
        'resubmittable_exam_types': resubmittable_exam_types,
        'existing_marks': existing_marks,
        'submission_status': submission_status,
    }
    
    return render(request, 'teacher_portal/class_student_list.html', context)

@login_required
def debug_submissions(request):
    """Debug view to check current state of submissions and marks"""
    from django.http import HttpResponse
    
    # Get current academic year
    current_academic_year = AcademicYear.objects.filter(is_current=True).first()
    if not current_academic_year:
        current_academic_year = AcademicYear.objects.first()
    
    # Get all submissions
    submissions = MarkSubmission.objects.all().select_related('teacher', 'subject', 'exam_type')
    
    # Get all marks
    marks = Marks.objects.all().select_related('student', 'subject', 'exam_type', 'teacher')
    
    debug_info = []
    debug_info.append(f"<h2>Debug Information</h2>")
    debug_info.append(f"<h3>Current Academic Year: {current_academic_year.year if current_academic_year else 'None'}</h3>")
    
    debug_info.append(f"<h3>Total Submissions: {submissions.count()}</h3>")
    for sub in submissions:
        debug_info.append(f"<p>Submission: {sub.teacher.name} - {sub.subject.name} - {sub.exam_type.name} - {sub.student_class} - {sub.academic_year.year} (Approved: {sub.is_approved}, Can Resubmit: {sub.can_resubmit})</p>")
    
    debug_info.append(f"<h3>Total Marks: {marks.count()}</h3>")
    for mark in marks[:20]:  # Show first 20 marks
        debug_info.append(f"<p>Mark: {mark.student.name} - {mark.subject.name} - {mark.exam_type.name} - {mark.marks_obtained}/{mark.total_marks} - Grade: {mark.grade} - Teacher: {mark.teacher.name}</p>")
    
    if marks.count() > 20:
        debug_info.append(f"<p>... and {marks.count() - 20} more marks</p>")
    
    return HttpResponse("<br>".join(debug_info))


# Teacher Messaging Views
@login_required
def messages_list(request):
    """View all messages for the logged-in teacher"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    # Get all messages for this teacher
    message_reads = MessageRead.objects.filter(
        teacher=request.user,
        message__is_active=True
    ).select_related('message', 'message__sender').order_by('-message__created_at')
    
    # Get unread count
    unread_count = message_reads.filter(is_read=False).count()
    
    context = {
        'message_reads': message_reads,
        'unread_count': unread_count,
        'total_messages': message_reads.count(),
    }
    return render(request, 'teacher_portal/messages_list.html', context)


@login_required
def message_detail(request, message_id):
    """View message details and mark as read"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    try:
        message_read = MessageRead.objects.select_related('message', 'message__sender').get(
            message_id=message_id,
            teacher=request.user
        )
        
        # Mark as read if not already read
        if not message_read.is_read:
            message_read.is_read = True
            message_read.read_at = timezone.now()
            message_read.save()
        
        # Get all replies for this message from this teacher
        replies = MessageReply.objects.filter(
            message=message_read.message,
            teacher=request.user
        ).order_by('created_at')
        
        # Get admin replies for each teacher reply and mark unread ones as read
        for reply in replies:
            reply.admin_replies_list = AdminReply.objects.filter(
                teacher_reply=reply
            ).select_related('admin').order_by('created_at')
            
            # Mark unread admin replies as read
            unread_admin_replies = reply.admin_replies_list.filter(is_read_by_teacher=False)
            if unread_admin_replies.exists():
                unread_admin_replies.update(
                    is_read_by_teacher=True,
                    read_by_teacher_at=timezone.now()
                )
        
        context = {
            'message_read': message_read,
            'message': message_read.message,
            'replies': replies,
        }
        
        return render(request, 'teacher_portal/message_detail.html', context)
        
    except MessageRead.DoesNotExist:
        messages.error(request, 'Message not found.')
        return redirect('teacher_portal:messages_list')

@login_required
def reply_to_message(request, message_id):
    """Reply to a message"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    try:
        message_read = MessageRead.objects.select_related('message', 'message__sender').get(
            message_id=message_id,
            teacher=request.user
        )
        
        if request.method == 'POST':
            reply_content = request.POST.get('reply_content')
            if reply_content:
                MessageReply.objects.create(
                    message=message_read.message,
                    teacher=request.user,
                    content=reply_content
                )
                messages.success(request, 'Reply sent successfully.')
                return redirect('teacher_portal:message_detail', message_id=message_id)
            else:
                messages.error(request, 'Please enter a reply.')
        
        context = {
            'message_read': message_read,
            'message': message_read.message,
        }
        
        return render(request, 'teacher_portal/reply_to_message.html', context)
        
    except MessageRead.DoesNotExist:
        messages.error(request, 'Message not found.')
        return redirect('teacher_portal:messages_list')


@login_required
def get_unread_messages_count(request):
    """AJAX endpoint to get unread messages count including admin replies"""
    if request.user.role != 'teacher':
        return JsonResponse({'count': 0})
    
    # Count unread messages
    unread_messages_count = MessageRead.objects.filter(
        teacher=request.user,
        message__is_active=True,
        is_read=False
    ).count()
    
    # Count unread admin replies
    unread_admin_replies_count = AdminReply.objects.filter(
        teacher_reply__teacher=request.user,
        is_read_by_teacher=False
    ).count()
    
    total_unread = unread_messages_count + unread_admin_replies_count
    
    return JsonResponse({
        'count': total_unread,
        'messages': unread_messages_count,
        'admin_replies': unread_admin_replies_count
    })


@login_required
def unread_messages_dashboard(request):
    """Dashboard view with charts and statistics for unread messages"""
    if request.user.role != 'teacher':
        return redirect('teacher_portal:dashboard')
    
    # Get all message reads for this teacher
    message_reads = MessageRead.objects.filter(
        teacher=request.user,
        message__is_active=True
    ).select_related('message', 'message__sender').order_by('-message__created_at')
    
    # Get unread admin replies
    unread_admin_replies = AdminReply.objects.filter(
        teacher_reply__teacher=request.user,
        is_read_by_teacher=False
    ).select_related('teacher_reply__message', 'admin').order_by('-created_at')
    
    # Calculate statistics
    total_messages = message_reads.count()
    unread_messages = message_reads.filter(is_read=False).count()
    read_messages = total_messages - unread_messages
    unread_admin_replies_count = unread_admin_replies.count()
    
    # Priority distribution for unread messages
    priority_stats = {
        'urgent': message_reads.filter(is_read=False, message__priority='urgent').count(),
        'high': message_reads.filter(is_read=False, message__priority='high').count(),
        'normal': message_reads.filter(is_read=False, message__priority='normal').count(),
        'low': message_reads.filter(is_read=False, message__priority='low').count(),
    }
    
    # Recent activity (last 7 days)
    from datetime import datetime, timedelta
    seven_days_ago = datetime.now() - timedelta(days=7)
    recent_messages = message_reads.filter(message__created_at__gte=seven_days_ago)
    recent_admin_replies = unread_admin_replies.filter(created_at__gte=seven_days_ago)
    
    context = {
        'total_messages': total_messages,
        'unread_messages': unread_messages,
        'read_messages': read_messages,
        'unread_admin_replies_count': unread_admin_replies_count,
        'priority_stats': priority_stats,
        'recent_messages': recent_messages[:5],  # Last 5 recent messages
        'recent_admin_replies': recent_admin_replies[:5],  # Last 5 recent admin replies
        'unread_message_reads': message_reads.filter(is_read=False)[:10],  # Top 10 unread
    }
    
    return render(request, 'teacher_portal/unread_messages_dashboard.html', context)

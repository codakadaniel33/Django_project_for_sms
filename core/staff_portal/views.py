from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum, Avg
from django.utils import timezone
from django.contrib import messages
from academics.models import User, Student, Subject, Marks, ExamType, AcademicYear, MarkSubmission, Message, MessageRead, MessageReply, AdminReply
from .forms import StaffRegistrationForm, LoginForm, StudentFilterForm, RemarkForm, StudentRegistrationForm, MarkEditForm, StaffProfileForm

def is_staff(user):
    return user.is_authenticated and user.role == 'staff'

def staff_register(request):
    if request.method == 'POST':
        form = StaffRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.username = form.cleaned_data['email']
            user.set_password(form.cleaned_data['password'])
            user.role = 'staff'
            user.is_superuser = True # Staff have full access
            user.is_staff = True
            user.save()
            messages.success(request, f'Staff account for "{user.name}" has been successfully created! You can now log in.')
            return redirect('staff_portal:login')
    else:
        form = StaffRegistrationForm()
    return render(request, 'staff_portal/register.html', {'form': form})

def staff_login(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = authenticate(request, username=email, password=password)
            if user is not None and user.role == 'staff':
                login(request, user)
                messages.success(request, f'Welcome back, {user.name}! You have successfully logged in to the Staff Portal.')
                return redirect('staff_portal:dashboard')
            else:
                form.add_error(None, 'Invalid credentials or you do not have permission to access this page.')
    else:
        form = LoginForm()
    return render(request, 'staff_portal/login.html', {'form': form})

@user_passes_test(is_staff)
def register_student(request):
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            student = form.save()
            messages.success(request, f'Student "{student.name}" has been successfully registered with admission number {student.admission_number}!')
            return redirect('staff_portal:dashboard')
    else:
        form = StudentRegistrationForm()
    return render(request, 'staff_portal/register_student.html', {'form': form})

@login_required
def staff_logout(request):
    logout(request)
    return redirect('staff_portal:login')

@user_passes_test(is_staff)
def dashboard(request):
    students = Student.objects.all()
    form = StudentFilterForm(request.GET)
    
    # Get current academic year using the automatic method
    current_academic_year = AcademicYear.get_or_create_current_year()
    
    # Default to current academic year if none selected
    selected_academic_year = current_academic_year

    if form.is_valid():
        if form.cleaned_data.get('academic_year'):
            selected_academic_year = form.cleaned_data['academic_year']
        if form.cleaned_data.get('student_class'):
            students = students.filter(student_class=form.cleaned_data['student_class'])
        if form.cleaned_data.get('subject'):
            students = students.filter(marks__subject=form.cleaned_data['subject'], marks__academic_year=selected_academic_year).distinct()
        if form.cleaned_data.get('exam_type'):
            students = students.filter(marks__exam_type=form.cleaned_data['exam_type'], marks__academic_year=selected_academic_year).distinct()
    
    # Show all students, regardless of whether they have marks or not
    # Only apply marks-based filtering if subject or exam_type filters are used
    if form.is_valid() and (form.cleaned_data.get('subject') or form.cleaned_data.get('exam_type')):
        # If filtering by subject or exam type, only show students with marks
        if selected_academic_year:
            students_to_show = students.filter(marks__academic_year=selected_academic_year).distinct()
        else:
            students_to_show = students
    else:
        # Otherwise show all students (including newly registered ones without marks)
        students_to_show = students

    context = {
        'students': students_to_show,
        'form': form,
        'current_academic_year': current_academic_year,
        'selected_academic_year': selected_academic_year,
    }
    return render(request, 'staff_portal/dashboard.html', context)

@user_passes_test(is_staff)
def student_result_slip(request, student_id):
    from academics.models import Subject, ExamType
    
    student = get_object_or_404(Student, id=student_id)
    exam_type_id = request.GET.get('exam_type')
    academic_year_id = request.GET.get('academic_year')
    
    # Get current academic year if none selected
    current_academic_year = AcademicYear.get_or_create_current_year()
    selected_academic_year = current_academic_year
    if academic_year_id:
        selected_academic_year = get_object_or_404(AcademicYear, id=academic_year_id)

    # Get all available exam types for this student and academic year
    available_exam_types = ExamType.objects.filter(
        marks__student=student, 
        marks__academic_year=selected_academic_year
    ).distinct()
    
    result_data = None
    if exam_type_id and selected_academic_year:
        exam_type = get_object_or_404(ExamType, id=exam_type_id)
        
        # Get all subjects and their marks for this student, exam type, and academic year
        all_subjects = Subject.objects.all()
        subject_marks = []
        total_marks_obtained = 0
        total_possible_marks = 0
        subjects_taken = 0
        
        for subject in all_subjects:
            try:
                mark = Marks.objects.get(
                    student=student,
                    subject=subject,
                    exam_type=exam_type,
                    academic_year=selected_academic_year
                )
                subject_marks.append({
                    'subject': subject,
                    'marks_obtained': mark.marks_obtained,
                    'total_marks': mark.total_marks,
                    'percentage': round((mark.marks_obtained / mark.total_marks) * 100, 1) if mark.marks_obtained else 0,
                    'grade': mark.grade,
                    'remark': mark.remark,
                    'teacher': mark.teacher
                })
                if mark.marks_obtained:
                    total_marks_obtained += mark.marks_obtained
                    total_possible_marks += mark.total_marks
                    subjects_taken += 1
            except Marks.DoesNotExist:
                subject_marks.append({
                    'subject': subject,
                    'marks_obtained': None,
                    'total_marks': 100,
                    'percentage': 0,
                    'grade': 'N/A',
                    'remark': 'Not taken',
                    'teacher': None
                })
        
        # Calculate overall statistics
        overall_percentage = round((total_marks_obtained / total_possible_marks) * 100, 1) if total_possible_marks > 0 else 0
        
        # Calculate overall grade based on percentage
        if overall_percentage >= 80:
            overall_grade = 'A'
        elif overall_percentage >= 65:
            overall_grade = 'B'
        elif overall_percentage >= 45:
            overall_grade = 'C'
        elif overall_percentage >= 30:
            overall_grade = 'D'
        else:
            overall_grade = 'F'
        
        # Calculate class rank
        all_students_in_class = Student.objects.filter(student_class=student.student_class)
        student_totals = []
        for s in all_students_in_class:
            student_total = Marks.objects.filter(
                student=s, 
                exam_type=exam_type, 
                academic_year=selected_academic_year
            ).aggregate(total=Sum('marks_obtained'))['total'] or 0
            student_totals.append((s.id, student_total, s.name))
        
        student_totals.sort(key=lambda x: x[1], reverse=True)
        
        rank = None
        total_students = len(student_totals)
        for i, (s_id, total, name) in enumerate(student_totals):
            if s_id == student.id:
                rank = i + 1
                break
        
        result_data = {
            'exam_type': exam_type,
            'subject_marks': subject_marks,
            'total_marks_obtained': total_marks_obtained,
            'total_possible_marks': total_possible_marks,
            'overall_percentage': overall_percentage,
            'overall_grade': overall_grade,
            'subjects_taken': subjects_taken,
            'rank': rank,
            'total_students': total_students,
            'half_total_students': total_students // 2,
            'academic_year': selected_academic_year
        }

    context = {
        'student': student,
        'result_data': result_data,
        'available_exam_types': available_exam_types,
        'selected_exam_type_id': exam_type_id,
        'selected_academic_year': selected_academic_year,
        'academic_years': AcademicYear.objects.all(),
        'current_academic_year': current_academic_year,
    }
    return render(request, 'staff_portal/student_result_slip.html', context)

@user_passes_test(is_staff)
def student_result_slip_print(request, student_id):
    from academics.models import Subject, ExamType
    
    student = get_object_or_404(Student, id=student_id)
    exam_type_id = request.GET.get('exam_type')
    academic_year_id = request.GET.get('academic_year')
    
    # Get current academic year if none selected
    current_academic_year = AcademicYear.get_or_create_current_year()
    selected_academic_year = current_academic_year
    if academic_year_id:
        selected_academic_year = get_object_or_404(AcademicYear, id=academic_year_id)

    # Get all available exam types for this student and academic year
    available_exam_types = ExamType.objects.filter(
        marks__student=student, 
        marks__academic_year=selected_academic_year
    ).distinct()
    
    result_data = None
    if exam_type_id and selected_academic_year:
        exam_type = get_object_or_404(ExamType, id=exam_type_id)
        
        # Get all subjects and their marks for this student, exam type, and academic year
        all_subjects = Subject.objects.all()
        subject_marks = []
        total_marks_obtained = 0
        total_possible_marks = 0
        subjects_taken = 0
        
        for subject in all_subjects:
            try:
                mark = Marks.objects.get(
                    student=student,
                    subject=subject,
                    exam_type=exam_type,
                    academic_year=selected_academic_year
                )
                subject_marks.append({
                    'subject': subject,
                    'marks_obtained': mark.marks_obtained,
                    'total_marks': mark.total_marks,
                    'percentage': round((mark.marks_obtained / mark.total_marks) * 100, 1) if mark.marks_obtained else 0,
                    'grade': mark.grade,
                    'remark': mark.remark,
                    'teacher': mark.teacher
                })
                if mark.marks_obtained:
                    total_marks_obtained += mark.marks_obtained
                    total_possible_marks += mark.total_marks
                    subjects_taken += 1
            except Marks.DoesNotExist:
                subject_marks.append({
                    'subject': subject,
                    'marks_obtained': None,
                    'total_marks': 100,
                    'percentage': 0,
                    'grade': 'N/A',
                    'remark': 'Not taken',
                    'teacher': None
                })
        
        # Calculate overall statistics
        overall_percentage = round((total_marks_obtained / total_possible_marks) * 100, 1) if total_possible_marks > 0 else 0
        
        # Calculate overall grade based on percentage
        if overall_percentage >= 80:
            overall_grade = 'A'
        elif overall_percentage >= 65:
            overall_grade = 'B'
        elif overall_percentage >= 45:
            overall_grade = 'C'
        elif overall_percentage >= 30:
            overall_grade = 'D'
        else:
            overall_grade = 'F'
        
        # Calculate class rank
        all_students_in_class = Student.objects.filter(student_class=student.student_class)
        student_totals = []
        for s in all_students_in_class:
            student_total = Marks.objects.filter(
                student=s, 
                exam_type=exam_type, 
                academic_year=selected_academic_year
            ).aggregate(total=Sum('marks_obtained'))['total'] or 0
            student_totals.append((s.id, student_total, s.name))
        
        student_totals.sort(key=lambda x: x[1], reverse=True)
        
        rank = None
        total_students = len(student_totals)
        for i, (s_id, total, name) in enumerate(student_totals):
            if s_id == student.id:
                rank = i + 1
                break
        
        result_data = {
            'exam_type': exam_type,
            'subject_marks': subject_marks,
            'total_marks_obtained': total_marks_obtained,
            'total_possible_marks': total_possible_marks,
            'overall_percentage': overall_percentage,
            'overall_grade': overall_grade,
            'subjects_taken': subjects_taken,
            'rank': rank,
            'total_students': total_students,
            'half_total_students': total_students // 2,
            'academic_year': selected_academic_year
        }

    context = {
        'student': student,
        'result_data': result_data,
        'available_exam_types': available_exam_types,
        'selected_exam_type_id': exam_type_id,
        'selected_academic_year': selected_academic_year,
        'academic_years': AcademicYear.objects.all(),
        'current_academic_year': current_academic_year,
    }
    return render(request, 'staff_portal/student_result_slip_print.html', context)

@user_passes_test(is_staff)
def edit_mark(request, mark_id):
    mark = get_object_or_404(Marks, id=mark_id)
    if request.method == 'POST':
        form = MarkEditForm(request.POST, instance=mark)
        if form.is_valid():
            updated_mark = form.save()
            messages.success(request, f'Mark for {updated_mark.student.name} in {updated_mark.subject.name} has been successfully updated!')
            return redirect('staff_portal:student_result_slip', student_id=mark.student.id)
    else:
        form = MarkEditForm(instance=mark)
    
    return render(request, 'staff_portal/edit_mark.html', {'form': form, 'mark': mark})

@user_passes_test(is_staff)
def delete_mark(request, mark_id):
    mark = get_object_or_404(Marks, id=mark_id)
    student_id = mark.student.id
    student_name = mark.student.name
    subject_name = mark.subject.name
    if request.method == 'POST':
        mark.delete()
        messages.success(request, f'Mark for {student_name} in {subject_name} has been successfully deleted!')
        return redirect('staff_portal:student_result_slip', student_id=student_id)
    
    return render(request, 'staff_portal/delete_mark_confirm.html', {'mark': mark})

@user_passes_test(is_staff)
def edit_student(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST, instance=student)
        if form.is_valid():
            updated_student = form.save()
            messages.success(request, f'Student "{updated_student.name}" has been successfully updated!')
            return redirect('staff_portal:dashboard')
    else:
        form = StudentRegistrationForm(instance=student)
    
    return render(request, 'staff_portal/edit_student.html', {'form': form, 'student': student})

@user_passes_test(is_staff)
def delete_student(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    if request.method == 'POST':
        student_name = student.name
        student_admission = student.admission_number
        student.delete()
        messages.success(request, f'Student "{student_name}" (Admission No: {student_admission}) has been successfully deleted!')
        return redirect('staff_portal:dashboard')
    
    return render(request, 'staff_portal/delete_student_confirm.html', {'student': student})

@user_passes_test(is_staff)
def view_results(request):
    # Get current academic year
    current_academic_year = AcademicYear.get_or_create_current_year()
    
    # Initialize form and students
    form = StudentFilterForm(request.GET)
    students = Student.objects.all()
    
    # Default to current academic year if none selected
    selected_academic_year = current_academic_year
    
    if form.is_valid():
        if form.cleaned_data.get('academic_year'):
            selected_academic_year = form.cleaned_data['academic_year']
        if form.cleaned_data.get('student_class'):
            students = students.filter(student_class=form.cleaned_data['student_class'])
        if form.cleaned_data.get('subject'):
            students = students.filter(marks__subject=form.cleaned_data['subject'], marks__academic_year=selected_academic_year).distinct()
        if form.cleaned_data.get('exam_type'):
            students = students.filter(marks__exam_type=form.cleaned_data['exam_type'], marks__academic_year=selected_academic_year).distinct()
    
    # Only show students with marks for the results view
    if selected_academic_year:
        students_with_results = students.filter(marks__academic_year=selected_academic_year).distinct()
    else:
        students_with_results = students.filter(marks__isnull=False).distinct()
    
    context = {
        'students': students_with_results,
        'form': form,
        'current_academic_year': current_academic_year,
        'selected_academic_year': selected_academic_year,
        'page_title': 'View Results'
    }
    return render(request, 'staff_portal/view_results.html', context)

@user_passes_test(is_staff)
def profile(request):
    if request.method == 'POST':
        form = StaffProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been successfully updated!')
            return redirect('staff_portal:profile')
    else:
        form = StaffProfileForm(instance=request.user)
    
    return render(request, 'staff_portal/profile.html', {'form': form})

@user_passes_test(is_staff)
def manage_submissions(request):
    # Get current academic year for display purposes
    current_academic_year = AcademicYear.objects.filter(is_current=True).first()
    if not current_academic_year:
        current_academic_year = AcademicYear.objects.first()
    
    # Get ALL submissions from database without any academic year filtering
    submissions = MarkSubmission.objects.all().select_related(
        'teacher', 'subject', 'exam_type', 'academic_year'
    ).order_by('-submitted_at')
    
    # Enhance submissions with marks data
    enhanced_submissions = []
    for submission in submissions:
        # Get all marks for this submission
        marks = Marks.objects.filter(
            teacher=submission.teacher,
            subject=submission.subject,
            exam_type=submission.exam_type,
            academic_year=submission.academic_year
        ).select_related('student')
        
        # Calculate statistics
        total_students = marks.count()
        submitted_marks = marks.filter(marks_obtained__isnull=False).count()
        average_marks = marks.aggregate(avg=Avg('marks_obtained'))['avg']
        
        # Grade distribution
        grade_counts = {
            'A': marks.filter(grade='A').count(),
            'B': marks.filter(grade='B').count(),
            'C': marks.filter(grade='C').count(),
            'D': marks.filter(grade='D').count(),
            'F': marks.filter(grade='F').count(),
        }
        
        # Create enhanced submission object
        enhanced_submission = {
            'submission': submission,
            'marks_data': {
                'total_students': total_students,
                'submitted_marks': submitted_marks,
                'average_marks': round(average_marks, 1) if average_marks else 0,
                'grade_distribution': grade_counts,
                'marks_list': marks[:10]  # Show first 10 marks for preview
            }
        }
        enhanced_submissions.append(enhanced_submission)
    
    # Filter by status if requested
    status_filter = request.GET.get('status')
    if status_filter == 'pending':
        enhanced_submissions = [item for item in enhanced_submissions if not item['submission'].is_approved]
    elif status_filter == 'approved':
        enhanced_submissions = [item for item in enhanced_submissions if item['submission'].is_approved]
    elif status_filter == 'can_resubmit':
        enhanced_submissions = [item for item in enhanced_submissions if item['submission'].can_resubmit]
    
    context = {
        'enhanced_submissions': enhanced_submissions,
        'current_academic_year': current_academic_year,
        'status_filter': status_filter,
        'total_submissions': len(enhanced_submissions)
    }
    
    return render(request, 'staff_portal/manage_submissions.html', context)

@user_passes_test(is_staff)
def approve_submission(request, submission_id):
    submission = get_object_or_404(MarkSubmission, id=submission_id)
    
    if request.method == 'POST':
        submission.is_approved = True
        submission.approved_by = request.user
        submission.approved_at = timezone.now()
        submission.save()
        
        messages.success(request, f'Submission by {submission.teacher.name} for {submission.subject.name} has been approved.')
        return redirect('staff_portal:manage_submissions')
    
    return render(request, 'staff_portal/approve_submission.html', {'submission': submission})

@user_passes_test(is_staff)
def allow_resubmission(request, submission_id):
    submission = get_object_or_404(MarkSubmission, id=submission_id)
    
    if request.method == 'POST':
        submission.can_resubmit = True
        submission.save()
        
        messages.success(request, f'Resubmission allowed for {submission.teacher.name} - {submission.subject.name}.')
        return redirect('staff_portal:manage_submissions')
    
    return render(request, 'staff_portal/allow_resubmission.html', {'submission': submission})

@user_passes_test(is_staff)
def block_resubmission(request, submission_id):
    submission = get_object_or_404(MarkSubmission, id=submission_id)
    
    if request.method == 'POST':
        submission.can_resubmit = False
        submission.save()
        
        messages.success(request, f'Resubmission blocked for {submission.teacher.name} - {submission.subject.name}.')
        return redirect('staff_portal:manage_submissions')
    
    return render(request, 'staff_portal/block_resubmission.html', {'submission': submission})


# Messaging Views
@user_passes_test(is_staff)
def manage_messages(request):
    """List all messages with statistics"""
    messages_list = Message.objects.all().order_by('-created_at')
    
    # Add reply counts to each message
    for message in messages_list:
        message.reply_count = MessageReply.objects.filter(message=message).count()
        message.unread_reply_count = MessageReply.objects.filter(
            message=message, 
            is_read_by_admin=False
        ).count()
    
    context = {
        'messages': messages_list,
        'total_messages': messages_list.count(),
    }
    
    return render(request, 'staff_portal/manage_messages.html', context)


@user_passes_test(is_staff)
def create_message(request):
    """Create a new message to all teachers"""
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        priority = request.POST.get('priority', 'normal')
        
        if title and content:
            # Create the message
            message = Message.objects.create(
                sender=request.user,
                title=title,
                content=content,
                priority=priority
            )
            
            # Create MessageRead entries for all teachers
            teachers = User.objects.filter(role='teacher')
            message_reads = []
            for teacher in teachers:
                message_reads.append(MessageRead(
                    message=message,
                    teacher=teacher,
                    is_read=False
                ))
            MessageRead.objects.bulk_create(message_reads)
            
            messages.success(request, f'Message "{title}" sent to {teachers.count()} teachers.')
            return redirect('staff_portal:manage_messages')
        else:
            messages.error(request, 'Please provide both title and content.')
    
    context = {
        'priority_choices': Message.PRIORITY_CHOICES,
    }
    return render(request, 'staff_portal/create_message.html', context)


@user_passes_test(is_staff)
def message_detail(request, message_id):
    """View message details and read statistics"""
    message = get_object_or_404(Message, id=message_id)
    
    # Get all MessageRead entries for this message
    message_reads = MessageRead.objects.filter(message=message).select_related('teacher')
    
    # Get all replies for this message
    replies = MessageReply.objects.filter(message=message).select_related('teacher').order_by('-created_at')
    
    # Calculate statistics
    total_teachers = message_reads.count()
    read_count = message_reads.filter(is_read=True).count()
    unread_count = total_teachers - read_count
    reply_count = replies.count()
    unread_replies_count = replies.filter(is_read_by_admin=False).count()
    
    # Calculate read percentage
    read_percentage = (read_count / total_teachers * 100) if total_teachers > 0 else 0
    
    context = {
        'message': message,
        'message_reads': message_reads,
        'replies': replies,
        'total_teachers': total_teachers,
        'read_count': read_count,
        'unread_count': unread_count,
        'reply_count': reply_count,
        'unread_replies_count': unread_replies_count,
        'read_percentage': read_percentage,
    }
    
    return render(request, 'staff_portal/message_detail.html', context)


@user_passes_test(is_staff)
def toggle_message_status(request, message_id):
    """Toggle message active/inactive status"""
    message = get_object_or_404(Message, id=message_id)
    message.is_active = not message.is_active
    message.save()

    status = "activated" if message.is_active else "deactivated"
    messages.success(request, f'Message "{message.title}" has been {status}.')

    return redirect('staff_portal:message_detail', message_id=message.id)


@user_passes_test(is_staff)
def mark_reply_as_read(request, reply_id):
    """Mark a teacher reply as read by admin"""
    reply = get_object_or_404(MessageReply, id=reply_id)

    if not reply.is_read_by_admin:
        reply.is_read_by_admin = True
        reply.read_by_admin_at = timezone.now()
        reply.save()
        messages.success(request, f'Reply from {reply.teacher.name} marked as read.')

    return redirect('staff_portal:message_detail', message_id=reply.message.id)


@user_passes_test(is_staff)
def admin_reply_to_teacher(request, reply_id):
    """Admin creates a private reply to a teacher's message reply"""
    teacher_reply = get_object_or_404(MessageReply, id=reply_id)
    
    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            # Create admin reply
            AdminReply.objects.create(
                teacher_reply=teacher_reply,
                admin=request.user,
                content=content
            )
            
            # Mark the teacher reply as read if not already
            if not teacher_reply.is_read_by_admin:
                teacher_reply.is_read_by_admin = True
                teacher_reply.read_by_admin_at = timezone.now()
                teacher_reply.save()
            
            messages.success(request, f'Private reply sent to {teacher_reply.teacher.name}.')
            return redirect('staff_portal:message_detail', message_id=teacher_reply.message.id)
        else:
            messages.error(request, 'Please provide reply content.')
    
    context = {
        'teacher_reply': teacher_reply,
        'message': teacher_reply.message,
    }
    
    return render(request, 'staff_portal/admin_reply_form.html', context)


@user_passes_test(is_staff)
def view_admin_replies(request, reply_id):
    """View all admin replies to a specific teacher reply"""
    teacher_reply = get_object_or_404(MessageReply, id=reply_id)
    admin_replies = AdminReply.objects.filter(teacher_reply=teacher_reply).select_related('admin').order_by('created_at')
    
    context = {
        'teacher_reply': teacher_reply,
        'admin_replies': admin_replies,
        'message': teacher_reply.message,
    }
    
    return render(request, 'staff_portal/view_admin_replies.html', context)


@user_passes_test(is_staff)
def message_analytics(request):
    """Message analytics dashboard with charts and statistics"""
    # Get all messages
    messages_queryset = Message.objects.all().select_related('sender')
    
    # Calculate statistics
    total_messages = messages_queryset.count()
    active_messages = messages_queryset.filter(is_active=True).count()
    inactive_messages = total_messages - active_messages
    
    # Priority distribution
    priority_stats = {
        'urgent': messages_queryset.filter(priority='urgent').count(),
        'high': messages_queryset.filter(priority='high').count(),
        'normal': messages_queryset.filter(priority='normal').count(),
        'low': messages_queryset.filter(priority='low').count(),
    }
    
    # Read statistics
    total_message_reads = MessageRead.objects.filter(message__is_active=True).count()
    read_message_reads = MessageRead.objects.filter(message__is_active=True, is_read=True).count()
    unread_message_reads = total_message_reads - read_message_reads
    
    # Teacher reply statistics
    total_teacher_replies = MessageReply.objects.count()
    read_teacher_replies = MessageReply.objects.filter(is_read_by_admin=True).count()
    unread_teacher_replies = total_teacher_replies - read_teacher_replies
    
    # Admin reply statistics
    total_admin_replies = AdminReply.objects.count()
    read_admin_replies = AdminReply.objects.filter(is_read_by_teacher=True).count()
    unread_admin_replies = total_admin_replies - read_admin_replies
    
    # Recent activity (last 7 days)
    from datetime import datetime, timedelta
    seven_days_ago = datetime.now() - timedelta(days=7)
    recent_messages = messages_queryset.filter(created_at__gte=seven_days_ago).order_by('-created_at')[:5]
    recent_teacher_replies = MessageReply.objects.filter(created_at__gte=seven_days_ago).select_related('teacher', 'message').order_by('-created_at')[:5]
    recent_admin_replies = AdminReply.objects.filter(created_at__gte=seven_days_ago).select_related('admin', 'teacher_reply__teacher', 'teacher_reply__message').order_by('-created_at')[:5]
    
    # Top active messages (most replies)
    messages_with_reply_count = []
    for message in messages_queryset.filter(is_active=True)[:10]:
        reply_count = MessageReply.objects.filter(message=message).count()
        messages_with_reply_count.append({
            'message': message,
            'reply_count': reply_count
        })
    messages_with_reply_count.sort(key=lambda x: x['reply_count'], reverse=True)
    
    # Prepare messages with calculated statistics for the table
    messages_with_stats = []
    for message in messages_queryset.order_by('-created_at'):
        # Calculate reply statistics
        reply_count = MessageReply.objects.filter(message=message).count()
        unread_reply_count = MessageReply.objects.filter(message=message, is_read_by_admin=False).count()
        
        # Calculate read statistics
        total_recipients = message.get_total_recipients()
        unread_count = message.get_unread_count()
        read_count = total_recipients - unread_count
        
        # Add calculated fields to message object
        message.reply_count = reply_count
        message.unread_reply_count = unread_reply_count
        message.get_read_count = read_count
        
        messages_with_stats.append(message)
    
    context = {
        'total_messages': total_messages,
        'active_messages': active_messages,
        'inactive_messages': inactive_messages,
        'priority_stats': priority_stats,
        'total_message_reads': total_message_reads,
        'read_message_reads': read_message_reads,
        'unread_message_reads': unread_message_reads,
        'total_teacher_replies': total_teacher_replies,
        'read_teacher_replies': read_teacher_replies,
        'unread_teacher_replies': unread_teacher_replies,
        'total_admin_replies': total_admin_replies,
        'read_admin_replies': read_admin_replies,
        'unread_admin_replies': unread_admin_replies,
        'recent_messages': recent_messages,
        'recent_teacher_replies': recent_teacher_replies,
        'recent_admin_replies': recent_admin_replies,
        'top_messages': messages_with_reply_count[:5],
        'messages': messages_with_stats,
    }
    
    return render(request, 'staff_portal/message_analytics.html', context)


@user_passes_test(is_staff)
def academic_analytics(request):
    """Academic results analytics dashboard with comprehensive statistics"""
    from django.db.models import Count, Avg, Q
    from academics.models import Marks, Student, Subject, ExamType, AcademicYear
    
    # Get current academic year
    current_year = AcademicYear.get_or_create_current_year()
    
    # Get all students, subjects, and exam types
    total_students = Student.objects.count()
    total_subjects = Subject.objects.count()
    total_exam_types = ExamType.objects.count()
    
    # Get all marks for current academic year
    current_marks = Marks.objects.filter(academic_year=current_year)
    total_marks_entries = current_marks.count()
    
    # Overall grade distribution
    grade_distribution = {
        'A': current_marks.filter(grade='A').count(),
        'B': current_marks.filter(grade='B').count(),
        'C': current_marks.filter(grade='C').count(),
        'D': current_marks.filter(grade='D').count(),
        'F': current_marks.filter(grade='F').count(),
    }
    
    # Pass/Fail statistics
    total_pass = grade_distribution['A'] + grade_distribution['B'] + grade_distribution['C'] + grade_distribution['D']
    total_fail = grade_distribution['F']
    pass_rate = (total_pass / total_marks_entries * 100) if total_marks_entries > 0 else 0
    
    # Class-wise performance
    class_performance = []
    for class_choice in Student.CLASS_CHOICES:
        class_name = class_choice[0]
        class_students = Student.objects.filter(student_class=class_name)
        class_marks = current_marks.filter(student__student_class=class_name)
        
        if class_marks.exists():
            class_avg = class_marks.aggregate(avg_marks=Avg('marks_obtained'))['avg_marks'] or 0
            class_pass = class_marks.filter(grade__in=['A', 'B', 'C', 'D']).count()
            class_total = class_marks.count()
            class_pass_rate = (class_pass / class_total * 100) if class_total > 0 else 0
            
            class_grade_dist = {
                'A': class_marks.filter(grade='A').count(),
                'B': class_marks.filter(grade='B').count(),
                'C': class_marks.filter(grade='C').count(),
                'D': class_marks.filter(grade='D').count(),
                'F': class_marks.filter(grade='F').count(),
            }
        else:
            class_avg = 0
            class_pass_rate = 0
            class_grade_dist = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'F': 0}
        
        class_performance.append({
            'class_name': class_name,
            'student_count': class_students.count(),
            'average_marks': round(class_avg, 2),
            'pass_rate': round(class_pass_rate, 2),
            'grade_distribution': class_grade_dist,
            'total_entries': class_marks.count() if class_marks.exists() else 0
        })
    
    # Subject-wise performance
    subject_performance = []
    for subject in Subject.objects.all():
        subject_marks = current_marks.filter(subject=subject)
        
        if subject_marks.exists():
            subject_avg = subject_marks.aggregate(avg_marks=Avg('marks_obtained'))['avg_marks'] or 0
            subject_pass = subject_marks.filter(grade__in=['A', 'B', 'C', 'D']).count()
            subject_total = subject_marks.count()
            subject_pass_rate = (subject_pass / subject_total * 100) if subject_total > 0 else 0
            
            subject_grade_dist = {
                'A': subject_marks.filter(grade='A').count(),
                'B': subject_marks.filter(grade='B').count(),
                'C': subject_marks.filter(grade='C').count(),
                'D': subject_marks.filter(grade='D').count(),
                'F': subject_marks.filter(grade='F').count(),
            }
        else:
            subject_avg = 0
            subject_pass_rate = 0
            subject_grade_dist = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'F': 0}
        
        subject_performance.append({
            'subject': subject,
            'average_marks': round(subject_avg, 2),
            'pass_rate': round(subject_pass_rate, 2),
            'grade_distribution': subject_grade_dist,
            'total_entries': subject_marks.count() if subject_marks.exists() else 0
        })
    
    # Exam type performance
    exam_type_performance = []
    for exam_type in ExamType.objects.all():
        exam_marks = current_marks.filter(exam_type=exam_type)
        
        if exam_marks.exists():
            exam_avg = exam_marks.aggregate(avg_marks=Avg('marks_obtained'))['avg_marks'] or 0
            exam_pass = exam_marks.filter(grade__in=['A', 'B', 'C', 'D']).count()
            exam_total = exam_marks.count()
            exam_pass_rate = (exam_pass / exam_total * 100) if exam_total > 0 else 0
        else:
            exam_avg = 0
            exam_pass_rate = 0
            exam_total = 0
        
        exam_type_performance.append({
            'exam_type': exam_type,
            'average_marks': round(exam_avg, 2),
            'pass_rate': round(exam_pass_rate, 2),
            'total_entries': exam_total
        })
    
    # Top performing students (highest average)
    from django.db.models import Avg
    top_students = []
    for student in Student.objects.all():
        student_marks = current_marks.filter(student=student)
        if student_marks.exists():
            avg_marks = student_marks.aggregate(avg=Avg('marks_obtained'))['avg']
            top_students.append({
                'student': student,
                'average_marks': round(avg_marks, 2),
                'total_subjects': student_marks.count()
            })
    
    top_students.sort(key=lambda x: x['average_marks'], reverse=True)
    top_students = top_students[:10]  # Top 10 students
    
    # Recent marks entries (latest 20 entries)
    recent_marks = current_marks.select_related('student', 'subject', 'exam_type').order_by('-id')[:20]
    
    # Academic year statistics
    academic_years_stats = []
    for year in AcademicYear.objects.all()[:5]:  # Last 5 years
        year_marks = Marks.objects.filter(academic_year=year)
        if year_marks.exists():
            year_avg = year_marks.aggregate(avg=Avg('marks_obtained'))['avg']
            year_pass = year_marks.filter(grade__in=['A', 'B', 'C', 'D']).count()
            year_total = year_marks.count()
            year_pass_rate = (year_pass / year_total * 100) if year_total > 0 else 0
        else:
            year_avg = 0
            year_pass_rate = 0
            year_total = 0
        
        academic_years_stats.append({
            'year': year,
            'average_marks': round(year_avg, 2),
            'pass_rate': round(year_pass_rate, 2),
            'total_entries': year_total
        })
    
    context = {
        'current_year': current_year,
        'total_students': total_students,
        'total_subjects': total_subjects,
        'total_exam_types': total_exam_types,
        'total_marks_entries': total_marks_entries,
        'grade_distribution': grade_distribution,
        'pass_rate': round(pass_rate, 2),
        'total_pass': total_pass,
        'total_fail': total_fail,
        'class_performance': class_performance,
        'subject_performance': subject_performance,
        'exam_type_performance': exam_type_performance,
        'top_students': top_students,
        'recent_marks': recent_marks,
        'academic_years_stats': academic_years_stats,
    }
    
    return render(request, 'staff_portal/academic_analytics.html', context)

from django import forms
from django.forms import inlineformset_factory
from academics.models import (
    TimeSlot, Timetable, TimetableEntry, TimetableNotification,
    Subject, User, AcademicYear, Student
)


class TimeSlotForm(forms.ModelForm):
    """Form for creating/editing time slots"""
    
    class Meta:
        model = TimeSlot
        fields = ['name', 'start_time', 'end_time', 'is_break', 'order']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Period 1, Break, Lunch'
            }),
            'start_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'end_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'is_break': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            })
        }
    
    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        
        if start_time and end_time:
            if start_time >= end_time:
                raise forms.ValidationError("End time must be after start time.")
        
        return cleaned_data


class TimetableForm(forms.ModelForm):
    """Form for creating/editing timetables"""
    
    class Meta:
        model = Timetable
        fields = [
            'name', 'academic_year', 'term', 'student_class',
            'effective_from', 'effective_to', 'is_active', 'notes'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Form 1 - Term 1 Timetable'
            }),
            'academic_year': forms.Select(attrs={
                'class': 'form-select'
            }),
            'term': forms.Select(attrs={
                'class': 'form-select'
            }),
            'student_class': forms.Select(attrs={
                'class': 'form-select'
            }),
            'effective_from': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'effective_to': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional notes about this timetable'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter academic years to show current and future years
        self.fields['academic_year'].queryset = AcademicYear.objects.all()
    
    def clean(self):
        cleaned_data = super().clean()
        effective_from = cleaned_data.get('effective_from')
        effective_to = cleaned_data.get('effective_to')
        
        if effective_from and effective_to:
            if effective_from >= effective_to:
                raise forms.ValidationError("End date must be after start date.")
        
        return cleaned_data


class TimetableEntryForm(forms.ModelForm):
    """Form for creating/editing individual timetable entries"""
    
    class Meta:
        model = TimetableEntry
        fields = ['day_of_week', 'time_slot', 'subject', 'teacher', 'room_number', 'notes']
        widgets = {
            'day_of_week': forms.Select(attrs={
                'class': 'form-select'
            }),
            'time_slot': forms.Select(attrs={
                'class': 'form-select'
            }),
            'subject': forms.Select(attrs={
                'class': 'form-select'
            }),
            'teacher': forms.Select(attrs={
                'class': 'form-select'
            }),
            'room_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Room 101, Lab A, Library'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Special instructions for this period...'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter teachers to show only teachers
        self.fields['teacher'].queryset = User.objects.filter(role='teacher')
        self.fields['teacher'].empty_label = "Select Teacher"
        self.fields['subject'].empty_label = "Select Subject"
        
        # Order time slots by their order field
        self.fields['time_slot'].queryset = TimeSlot.objects.all().order_by('order')


class BulkTimetableEntryForm(forms.Form):
    """Form for bulk creating timetable entries"""
    
    day_of_week = forms.ChoiceField(
        choices=Timetable.DAY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    def __init__(self, *args, **kwargs):
        timetable = kwargs.pop('timetable', None)
        super().__init__(*args, **kwargs)
        
        if timetable:
            # Create fields for each time slot
            time_slots = TimeSlot.objects.all().order_by('order')
            for slot in time_slots:
                if slot.is_break:
                    # For break periods, just show the break name
                    self.fields[f'slot_{slot.id}_break'] = forms.CharField(
                        initial=slot.name,
                        widget=forms.TextInput(attrs={
                            'class': 'form-control',
                            'readonly': True,
                            'style': 'background-color: #f8f9fa;'
                        }),
                        required=False,
                        label=f"{slot.name} ({slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')})"
                    )
                else:
                    # For teaching periods, show subject and teacher dropdowns
                    self.fields[f'slot_{slot.id}_subject'] = forms.ModelChoiceField(
                        queryset=Subject.objects.all(),
                        empty_label="Select Subject",
                        widget=forms.Select(attrs={'class': 'form-select'}),
                        required=False,
                        label=f"{slot.name} - Subject ({slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')})"
                    )
                    
                    self.fields[f'slot_{slot.id}_teacher'] = forms.ModelChoiceField(
                        queryset=User.objects.filter(role='teacher'),
                        empty_label="Select Teacher",
                        widget=forms.Select(attrs={'class': 'form-select'}),
                        required=False,
                        label=f"{slot.name} - Teacher"
                    )
                    
                    self.fields[f'slot_{slot.id}_room'] = forms.CharField(
                        max_length=50,
                        widget=forms.TextInput(attrs={
                            'class': 'form-control',
                            'placeholder': 'Room number'
                        }),
                        required=False,
                        label=f"{slot.name} - Room"
                    )


class TimetableNotificationForm(forms.ModelForm):
    """Form for creating timetable notifications"""
    
    class Meta:
        model = TimetableNotification
        fields = ['notification_type', 'title', 'message']
        widgets = {
            'notification_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Notification title...'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Notification message...'
            })
        }


class TimetableFilterForm(forms.Form):
    """Form for filtering timetables"""
    
    academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all(),
        empty_label="All Academic Years",
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False
    )
    
    term = forms.ChoiceField(
        choices=[('', 'All Terms')] + list(Timetable.TERM_CHOICES),
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False
    )
    
    student_class = forms.ChoiceField(
        choices=[('', 'All Classes')] + list(Student.CLASS_CHOICES),
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False
    )
    
    is_active = forms.ChoiceField(
        choices=[
            ('', 'All Timetables'),
            ('true', 'Active Only'),
            ('false', 'Inactive Only')
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False
    )


# Formset for managing multiple timetable entries
TimetableEntryFormSet = inlineformset_factory(
    Timetable,
    TimetableEntry,
    form=TimetableEntryForm,
    extra=0,
    can_delete=True,
    fields=['day_of_week', 'time_slot', 'subject', 'teacher', 'room_number', 'notes']
)

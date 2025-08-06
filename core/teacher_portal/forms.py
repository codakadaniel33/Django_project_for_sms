from django import forms
from academics.models import User

class LoginForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}))

class MarkForm(forms.Form):
    marks_obtained = forms.IntegerField(label="Marks Obtained", min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    total_marks = forms.IntegerField(label="Total Marks", min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    # remark will be auto-filled based on grade

class TeacherProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['name', 'email', 'profile_picture']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control'}),
        }
from academics.models import User, Marks, Subject, Student, AcademicYear

class TeacherRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    subjects_taught = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )
    classes_assigned = forms.MultipleChoiceField(
        choices=Student.CLASS_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Classes Assigned"
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'password', 'subjects_taught', 'classes_assigned']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def clean_confirm_password(self):
        password = self.cleaned_data.get('password')
        confirm_password = self.cleaned_data.get('confirm_password')
        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords don't match")
        return confirm_password

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.role = 'teacher'
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            # Handling ManyToMany and CharField for multiple choices
            user.subjects_taught.set(self.cleaned_data['subjects_taught'])
            user.classes_assigned = ",".join(self.cleaned_data['classes_assigned'])
            user.save()
        return user

class LoginForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))

class MarksForm(forms.ModelForm):
    student_name = forms.CharField(disabled=True, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    marks_obtained = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Marks
        fields = ['student_name', 'marks_obtained', 'total_marks']  # remark will be auto-filled
        widgets = {
            'total_marks': forms.NumberInput(attrs={'class': 'form-control'}),
        }

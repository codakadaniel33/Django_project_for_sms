#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from academics.models import AcademicYear, Subject, Student

print("=== Debugging Timetable Creation ===")

# Check Academic Years
print("\n1. Academic Years:")
academic_years = AcademicYear.objects.all()
if academic_years.exists():
    for year in academic_years:
        print(f"   - {year.year} (Current: {year.is_current})")
else:
    print("   No academic years found! Creating them...")
    AcademicYear.generate_years()
    academic_years = AcademicYear.objects.all()
    for year in academic_years:
        print(f"   - {year.year} (Current: {year.is_current})")

# Check Subjects
print("\n2. Subjects:")
subjects = Subject.objects.all()
if subjects.exists():
    for subject in subjects[:5]:  # Show first 5
        print(f"   - {subject.name}")
    if subjects.count() > 5:
        print(f"   ... and {subjects.count() - 5} more")
else:
    print("   No subjects found!")

# Check Student Classes
print("\n3. Student Class Choices:")
for choice in Student.CLASS_CHOICES:
    print(f"   - {choice[0]}: {choice[1]}")

print("\n=== Debug Complete ===")

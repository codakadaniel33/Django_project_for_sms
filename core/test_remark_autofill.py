#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from academics.models import Marks, Student, Subject, ExamType, User

# Test automatic remark filling
print("Testing automatic remark filling...")

# Get or create test data
try:
    student = Student.objects.first()
    subject = Subject.objects.first()
    exam_type = ExamType.objects.first()
    teacher = User.objects.filter(role='teacher').first()
    
    if not all([student, subject, exam_type, teacher]):
        print("Missing test data. Please ensure you have students, subjects, exam types, and teachers in the database.")
        exit(1)
    
    # Test different grade scenarios
    test_cases = [
        {'marks': 85, 'expected_grade': 'A', 'expected_remark': 'Pass'},
        {'marks': 70, 'expected_grade': 'B', 'expected_remark': 'Pass'},
        {'marks': 50, 'expected_grade': 'C', 'expected_remark': 'Pass'},
        {'marks': 35, 'expected_grade': 'D', 'expected_remark': 'Pass'},
        {'marks': 20, 'expected_grade': 'F', 'expected_remark': 'Fail'},
    ]
    
    for i, test_case in enumerate(test_cases):
        # Create or update a mark
        mark, created = Marks.objects.update_or_create(
            student=student,
            subject=subject,
            exam_type=exam_type,
            defaults={
                'marks_obtained': test_case['marks'],
                'total_marks': 100,
                'teacher': teacher
            }
        )
        
        print(f"Test {i+1}: Marks={test_case['marks']}, Grade={mark.grade}, Remark='{mark.remark}'")
        
        # Verify the results
        if mark.grade == test_case['expected_grade'] and mark.remark == test_case['expected_remark']:
            print(f"✅ PASS: Expected grade {test_case['expected_grade']} and remark '{test_case['expected_remark']}'")
        else:
            print(f"❌ FAIL: Expected grade {test_case['expected_grade']} and remark '{test_case['expected_remark']}', got grade {mark.grade} and remark '{mark.remark}'")
        print()
    
    print("Test completed!")
    
except Exception as e:
    print(f"Error during testing: {e}")

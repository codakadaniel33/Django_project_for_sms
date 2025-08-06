#!/usr/bin/env python
"""
Demo script to set up class teachers for the SMS timetable notification system.
This shows how to assign teachers to specific classes so they receive timetable notifications.
"""

import os
import sys
import django

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from academics.models import User, Timetable, TimetableNotification, TimetableNotificationRead

def setup_class_teachers():
    """Set up class teachers for demonstration"""
    print("🏫 Setting up Class Teachers for SMS Timetable Notifications")
    print("=" * 60)
    
    # Get all teachers
    teachers = User.objects.filter(role='teacher')
    
    if not teachers.exists():
        print("❌ No teachers found! Please create some teacher accounts first.")
        return
    
    print(f"📋 Found {teachers.count()} teachers:")
    for i, teacher in enumerate(teachers, 1):
        print(f"   {i}. {teacher.get_full_name() or teacher.username} ({teacher.email})")
    
    print("\n🎯 Assigning Class Teachers:")
    
    # Assign class teachers
    class_assignments = [
        ('Form 1', 'Form 1'),
        ('Form 2', 'Form 2'), 
        ('Form 3', 'Form 3'),
        ('Form 4', 'Form 4'),
    ]
    
    assigned_count = 0
    for i, (class_name, class_value) in enumerate(class_assignments):
        if i < teachers.count():
            teacher = teachers[i]
            teacher.classes_assigned = class_value
            teacher.save()
            print(f"   ✅ {teacher.get_full_name() or teacher.username} → {class_name} Class Teacher")
            assigned_count += 1
        else:
            print(f"   ⚠️  No teacher available for {class_name}")
    
    print(f"\n📊 Summary: {assigned_count} class teachers assigned")
    
    return assigned_count

def show_current_assignments():
    """Show current class teacher assignments"""
    print("\n📚 Current Class Teacher Assignments:")
    print("-" * 40)
    
    class_teachers = User.objects.filter(
        role='teacher',
        classes_assigned__isnull=False
    ).exclude(classes_assigned='')
    
    if class_teachers.exists():
        for teacher in class_teachers:
            print(f"   👨‍🏫 {teacher.get_full_name() or teacher.username}")
            print(f"      📧 {teacher.email}")
            print(f"      🏫 Classes: {teacher.classes_assigned}")
            print()
    else:
        print("   ❌ No class teachers assigned yet")

def test_notification_system():
    """Test the class teacher notification system"""
    print("\n🔔 Testing Notification System:")
    print("-" * 40)
    
    # Get a sample timetable
    timetable = Timetable.objects.first()
    
    if not timetable:
        print("   ❌ No timetables found! Create a timetable first.")
        return
    
    print(f"   📅 Testing with: {timetable.name}")
    print(f"   🏫 Class: {timetable.student_class}")
    
    # Find class teacher
    class_teacher = User.objects.filter(
        role='teacher',
        classes_assigned__icontains=timetable.student_class
    ).first()
    
    if class_teacher:
        print(f"   ✅ Class teacher found: {class_teacher.get_full_name() or class_teacher.username}")
        print(f"   📧 Will receive notification: {class_teacher.email}")
    else:
        print(f"   ⚠️  No class teacher found for {timetable.student_class}")
        print("   📝 Notification will go to subject teachers instead")

def main():
    """Main demo function"""
    print("🎓 SMS Class Teacher Notification System Demo")
    print("=" * 50)
    
    # Show current state
    show_current_assignments()
    
    # Set up class teachers
    setup_class_teachers()
    
    # Show updated assignments
    show_current_assignments()
    
    # Test notification system
    test_notification_system()
    
    print("\n" + "=" * 50)
    print("✅ Demo completed!")
    print("\n📋 Next Steps:")
    print("   1. Create/publish a timetable for Form 1")
    print("   2. Check that only the Form 1 class teacher receives notification")
    print("   3. Verify notification appears on teacher dashboard")
    print("   4. Test with other classes (Form 2, 3, 4)")

if __name__ == "__main__":
    main()

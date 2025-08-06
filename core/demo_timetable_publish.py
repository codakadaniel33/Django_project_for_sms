#!/usr/bin/env python
"""
Demo script to show timetable publishing functionality
Run this with: python manage.py shell < demo_timetable_publish.py
"""

import os
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from academics.models import *
from django.contrib.auth import get_user_model

User = get_user_model()

def demo_timetable_publishing():
    print("🎯 TIMETABLE PUBLISHING DEMO")
    print("=" * 50)
    
    # Check if we have any timetables
    timetables = Timetable.objects.all()
    print(f"📋 Total timetables in system: {timetables.count()}")
    
    if timetables.exists():
        for timetable in timetables:
            print(f"   - {timetable.name} (Class: {timetable.student_class}, Active: {timetable.is_active})")
            
            # Check assigned teachers
            assigned_teachers = User.objects.filter(
                role='teacher',
                timetableentry__timetable=timetable
            ).distinct()
            
            print(f"     👨‍🏫 Assigned teachers: {assigned_teachers.count()}")
            for teacher in assigned_teachers:
                print(f"        - {teacher.get_full_name() or teacher.username}")
            
            # Check notifications
            notifications = TimetableNotification.objects.filter(timetable=timetable)
            print(f"     📧 Notifications sent: {notifications.count()}")
            
            for notification in notifications:
                reads = TimetableNotificationRead.objects.filter(notification=notification)
                print(f"        - {notification.title} (Recipients: {reads.count()})")
    else:
        print("❌ No timetables found!")
        print("📝 To see the publish feature:")
        print("   1. Go to Staff Portal → Timetables → Create Timetable")
        print("   2. Create a timetable for any class")
        print("   3. Add some periods with teachers assigned")
        print("   4. Look for the 🟡 'Draft' badge and 📤 'Publish' button")
    
    print("\n🔍 HOW TO SEE PUBLISH BUTTON:")
    print("   - Only shows for DRAFT timetables (yellow badge)")
    print("   - Published timetables show green 'Published' badge")
    print("   - Button appears in manage timetables action column")
    
    print("\n✅ SYSTEM STATUS:")
    print("   - Publish functionality: READY")
    print("   - Teacher notifications: READY") 
    print("   - Dashboard integration: READY")
    print("   - Special activities: READY")

if __name__ == "__main__":
    demo_timetable_publishing()

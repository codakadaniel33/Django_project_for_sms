#!/usr/bin/env python
"""
Script to create extended time slots for day and evening classes up to 10:30 PM
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from academics.models import TimeSlot
from datetime import time

def create_extended_time_slots():
    """Create comprehensive time slots from morning to evening (up to 10:30 PM)"""
    
    # Clear existing time slots
    existing_count = TimeSlot.objects.count()
    if existing_count > 0:
        confirm = input(f"Found {existing_count} existing time slots. Delete them and create new ones? (yes/no): ")
        if confirm.lower() in ['yes', 'y']:
            TimeSlot.objects.all().delete()
            print(f"Deleted {existing_count} existing time slots.")
        else:
            print("Keeping existing time slots. Adding new ones...")
    
    # Extended time slots for full day + evening schedule
    time_slots_data = [
        # Morning Sessions (8:00 AM - 12:00 PM)
        {'name': 'Period 1', 'start_time': time(8, 0), 'end_time': time(8, 40), 'order': 1, 'is_break': False},
        {'name': 'Period 2', 'start_time': time(8, 40), 'end_time': time(9, 20), 'order': 2, 'is_break': False},
        {'name': 'Morning Break', 'start_time': time(9, 20), 'end_time': time(9, 40), 'order': 3, 'is_break': True},
        {'name': 'Period 3', 'start_time': time(9, 40), 'end_time': time(10, 20), 'order': 4, 'is_break': False},
        {'name': 'Period 4', 'start_time': time(10, 20), 'end_time': time(11, 0), 'order': 5, 'is_break': False},
        {'name': 'Period 5', 'start_time': time(11, 0), 'end_time': time(11, 40), 'order': 6, 'is_break': False},
        {'name': 'Period 6', 'start_time': time(11, 40), 'end_time': time(12, 20), 'order': 7, 'is_break': False},
        
        # Lunch Break
        {'name': 'Lunch Break', 'start_time': time(12, 20), 'end_time': time(13, 20), 'order': 8, 'is_break': True},
        
        # Afternoon Sessions (1:20 PM - 5:00 PM)
        {'name': 'Period 7', 'start_time': time(13, 20), 'end_time': time(14, 0), 'order': 9, 'is_break': False},
        {'name': 'Period 8', 'start_time': time(14, 0), 'end_time': time(14, 40), 'order': 10, 'is_break': False},
        {'name': 'Afternoon Break', 'start_time': time(14, 40), 'end_time': time(15, 0), 'order': 11, 'is_break': True},
        {'name': 'Period 9', 'start_time': time(15, 0), 'end_time': time(15, 40), 'order': 12, 'is_break': False},
        {'name': 'Period 10', 'start_time': time(15, 40), 'end_time': time(16, 20), 'order': 13, 'is_break': False},
        {'name': 'Period 11', 'start_time': time(16, 20), 'end_time': time(17, 0), 'order': 14, 'is_break': False},
        
        # Evening Break
        {'name': 'Evening Break', 'start_time': time(17, 0), 'end_time': time(17, 30), 'order': 15, 'is_break': True},
        
        # Evening Sessions (5:30 PM - 10:30 PM)
        {'name': 'Evening Period 1', 'start_time': time(17, 30), 'end_time': time(18, 10), 'order': 16, 'is_break': False},
        {'name': 'Evening Period 2', 'start_time': time(18, 10), 'end_time': time(18, 50), 'order': 17, 'is_break': False},
        {'name': 'Evening Period 3', 'start_time': time(18, 50), 'end_time': time(19, 30), 'order': 18, 'is_break': False},
        {'name': 'Dinner Break', 'start_time': time(19, 30), 'end_time': time(20, 0), 'order': 19, 'is_break': True},
        {'name': 'Evening Period 4', 'start_time': time(20, 0), 'end_time': time(20, 40), 'order': 20, 'is_break': False},
        {'name': 'Evening Period 5', 'start_time': time(20, 40), 'end_time': time(21, 20), 'order': 21, 'is_break': False},
        {'name': 'Evening Period 6', 'start_time': time(21, 20), 'end_time': time(22, 0), 'order': 22, 'is_break': False},
        {'name': 'Night Period', 'start_time': time(22, 0), 'end_time': time(22, 30), 'order': 23, 'is_break': False},
    ]
    
    created_count = 0
    for slot_data in time_slots_data:
        time_slot, created = TimeSlot.objects.get_or_create(
            name=slot_data['name'],
            defaults=slot_data
        )
        if created:
            created_count += 1
            print(f"✅ Created: {slot_data['name']} ({slot_data['start_time'].strftime('%H:%M')} - {slot_data['end_time'].strftime('%H:%M')})")
        else:
            print(f"⚠️  Already exists: {slot_data['name']}")
    
    print(f"\n🎉 Successfully created {created_count} new time slots!")
    print(f"📊 Total time slots in system: {TimeSlot.objects.count()}")
    
    # Show summary
    print("\n📋 SCHEDULE SUMMARY:")
    print("=" * 50)
    print("🌅 MORNING SESSIONS (8:00 AM - 12:20 PM)")
    print("   • 6 teaching periods (40 min each)")
    print("   • 1 morning break (20 min)")
    
    print("\n🍽️  LUNCH BREAK (12:20 PM - 1:20 PM)")
    print("   • 1 hour lunch break")
    
    print("\n☀️  AFTERNOON SESSIONS (1:20 PM - 5:00 PM)")
    print("   • 5 teaching periods (40 min each)")
    print("   • 1 afternoon break (20 min)")
    
    print("\n🌆 EVENING SESSIONS (5:30 PM - 10:30 PM)")
    print("   • 6 teaching periods (40 min each)")
    print("   • 1 evening break (30 min)")
    print("   • 1 dinner break (30 min)")
    
    print("\n📈 TOTAL CAPACITY:")
    teaching_periods = TimeSlot.objects.filter(is_break=False).count()
    break_periods = TimeSlot.objects.filter(is_break=True).count()
    print(f"   • {teaching_periods} teaching periods per day")
    print(f"   • {break_periods} break periods")
    print(f"   • Schedule runs from 8:00 AM to 10:30 PM")
    
    print("\n💡 USAGE TIPS:")
    print("   • Use morning/afternoon slots for regular day classes")
    print("   • Use evening slots for adult education, part-time courses")
    print("   • Night period can be used for special programs")
    print("   • Break periods are automatically protected from editing")

def create_basic_day_schedule():
    """Create a basic day schedule (8:00 AM - 5:00 PM) for schools that don't need evening classes"""
    
    # Clear existing time slots
    existing_count = TimeSlot.objects.count()
    if existing_count > 0:
        confirm = input(f"Found {existing_count} existing time slots. Delete them and create new ones? (yes/no): ")
        if confirm.lower() in ['yes', 'y']:
            TimeSlot.objects.all().delete()
            print(f"Deleted {existing_count} existing time slots.")
        else:
            print("Keeping existing time slots. Adding new ones...")
    
    # Basic day schedule
    time_slots_data = [
        {'name': 'Period 1', 'start_time': time(8, 0), 'end_time': time(8, 40), 'order': 1, 'is_break': False},
        {'name': 'Period 2', 'start_time': time(8, 40), 'end_time': time(9, 20), 'order': 2, 'is_break': False},
        {'name': 'Morning Break', 'start_time': time(9, 20), 'end_time': time(9, 40), 'order': 3, 'is_break': True},
        {'name': 'Period 3', 'start_time': time(9, 40), 'end_time': time(10, 20), 'order': 4, 'is_break': False},
        {'name': 'Period 4', 'start_time': time(10, 20), 'end_time': time(11, 0), 'order': 5, 'is_break': False},
        {'name': 'Period 5', 'start_time': time(11, 0), 'end_time': time(11, 40), 'order': 6, 'is_break': False},
        {'name': 'Period 6', 'start_time': time(11, 40), 'end_time': time(12, 20), 'order': 7, 'is_break': False},
        {'name': 'Lunch Break', 'start_time': time(12, 20), 'end_time': time(13, 20), 'order': 8, 'is_break': True},
        {'name': 'Period 7', 'start_time': time(13, 20), 'end_time': time(14, 0), 'order': 9, 'is_break': False},
        {'name': 'Period 8', 'start_time': time(14, 0), 'end_time': time(14, 40), 'order': 10, 'is_break': False},
        {'name': 'Afternoon Break', 'start_time': time(14, 40), 'end_time': time(15, 0), 'order': 11, 'is_break': True},
        {'name': 'Period 9', 'start_time': time(15, 0), 'end_time': time(15, 40), 'order': 12, 'is_break': False},
        {'name': 'Period 10', 'start_time': time(15, 40), 'end_time': time(16, 20), 'order': 13, 'is_break': False},
        {'name': 'Period 11', 'start_time': time(16, 20), 'end_time': time(17, 0), 'order': 14, 'is_break': False},
    ]
    
    created_count = 0
    for slot_data in time_slots_data:
        time_slot, created = TimeSlot.objects.get_or_create(
            name=slot_data['name'],
            defaults=slot_data
        )
        if created:
            created_count += 1
            print(f"✅ Created: {slot_data['name']} ({slot_data['start_time'].strftime('%H:%M')} - {slot_data['end_time'].strftime('%H:%M')})")
    
    print(f"\n🎉 Successfully created {created_count} new time slots!")
    print(f"📊 Total time slots in system: {TimeSlot.objects.count()}")

if __name__ == "__main__":
    print("🕐 Extended Time Slots Setup")
    print("=" * 40)
    
    choice = input("Choose setup type:\n1. Extended schedule (8:00 AM - 10:30 PM)\n2. Basic day schedule (8:00 AM - 5:00 PM)\nEnter choice (1 or 2): ")
    
    if choice == "1":
        create_extended_time_slots()
    elif choice == "2":
        create_basic_day_schedule()
    else:
        print("Invalid choice. Exiting...")

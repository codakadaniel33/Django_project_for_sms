#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from academics.models import TimeSlot
from datetime import time

print("Setting up Time Slots...")

# Check if time slots already exist
if TimeSlot.objects.exists():
    print("Time slots already exist:")
    for slot in TimeSlot.objects.all().order_by('order'):
        print(f"  - {slot}")
else:
    # Create standard time slots
    standard_slots = [
        {'name': 'Assembly', 'start_time': time(7, 30), 'end_time': time(8, 0), 'is_break': True, 'order': 1},
        {'name': 'Period 1', 'start_time': time(8, 0), 'end_time': time(8, 40), 'is_break': False, 'order': 2},
        {'name': 'Period 2', 'start_time': time(8, 40), 'end_time': time(9, 20), 'is_break': False, 'order': 3},
        {'name': 'Period 3', 'start_time': time(9, 20), 'end_time': time(10, 0), 'is_break': False, 'order': 4},
        {'name': 'Morning Break', 'start_time': time(10, 0), 'end_time': time(10, 20), 'is_break': True, 'order': 5},
        {'name': 'Period 4', 'start_time': time(10, 20), 'end_time': time(11, 0), 'is_break': False, 'order': 6},
        {'name': 'Period 5', 'start_time': time(11, 0), 'end_time': time(11, 40), 'is_break': False, 'order': 7},
        {'name': 'Period 6', 'start_time': time(11, 40), 'end_time': time(12, 20), 'is_break': False, 'order': 8},
        {'name': 'Lunch Break', 'start_time': time(12, 20), 'end_time': time(13, 0), 'is_break': True, 'order': 9},
        {'name': 'Period 7', 'start_time': time(13, 0), 'end_time': time(13, 40), 'is_break': False, 'order': 10},
        {'name': 'Period 8', 'start_time': time(13, 40), 'end_time': time(14, 20), 'is_break': False, 'order': 11},
    ]
    
    created_count = 0
    for slot_data in standard_slots:
        slot, created = TimeSlot.objects.get_or_create(
            name=slot_data['name'],
            defaults=slot_data
        )
        if created:
            created_count += 1
            print(f"  Created: {slot}")
        else:
            print(f"  Exists: {slot}")
    
    print(f"Setup complete! Created {created_count} new time slots.")

print("Time slots setup complete!")

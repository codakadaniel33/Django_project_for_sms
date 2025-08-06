#!/usr/bin/env python
"""
Script to delete existing timetable drafts and entries
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from academics.models import Timetable, TimetableEntry

def delete_all_timetables():
    """Delete all existing timetables and their entries"""
    
    # Get counts before deletion
    timetable_count = Timetable.objects.count()
    entry_count = TimetableEntry.objects.count()
    
    print(f"Found {timetable_count} timetables and {entry_count} timetable entries")
    
    if timetable_count == 0:
        print("No timetables found to delete.")
        return
    
    # Show existing timetables
    print("\nExisting timetables:")
    for timetable in Timetable.objects.all():
        print(f"- ID: {timetable.id}, Name: {timetable.name}, Class: {timetable.student_class}, "
              f"Year: {timetable.academic_year.year}, Term: {timetable.get_term_display()}")
    
    # Confirm deletion
    confirm = input(f"\nAre you sure you want to delete all {timetable_count} timetables? (yes/no): ")
    
    if confirm.lower() in ['yes', 'y']:
        # Delete all timetable entries first (due to foreign key constraints)
        deleted_entries = TimetableEntry.objects.all().delete()
        print(f"Deleted {deleted_entries[0]} timetable entries")
        
        # Delete all timetables
        deleted_timetables = Timetable.objects.all().delete()
        print(f"Deleted {deleted_timetables[0]} timetables")
        
        print("✅ All timetables have been successfully deleted!")
    else:
        print("❌ Deletion cancelled.")

def delete_specific_timetable():
    """Delete a specific timetable by ID"""
    
    # Show existing timetables
    timetables = Timetable.objects.all()
    if not timetables:
        print("No timetables found.")
        return
    
    print("\nExisting timetables:")
    for timetable in timetables:
        entry_count = TimetableEntry.objects.filter(timetable=timetable).count()
        print(f"- ID: {timetable.id}, Name: {timetable.name}, Class: {timetable.student_class}, "
              f"Entries: {entry_count}")
    
    try:
        timetable_id = int(input("\nEnter the ID of the timetable to delete: "))
        timetable = Timetable.objects.get(id=timetable_id)
        
        entry_count = TimetableEntry.objects.filter(timetable=timetable).count()
        print(f"\nTimetable: {timetable.name} ({timetable.student_class})")
        print(f"Entries: {entry_count}")
        
        confirm = input("Are you sure you want to delete this timetable? (yes/no): ")
        
        if confirm.lower() in ['yes', 'y']:
            # Delete entries first
            TimetableEntry.objects.filter(timetable=timetable).delete()
            # Delete timetable
            timetable.delete()
            print("✅ Timetable deleted successfully!")
        else:
            print("❌ Deletion cancelled.")
            
    except (ValueError, Timetable.DoesNotExist):
        print("❌ Invalid timetable ID.")

if __name__ == "__main__":
    print("🗑️  Timetable Deletion Tool")
    print("=" * 30)
    
    choice = input("Choose an option:\n1. Delete ALL timetables\n2. Delete specific timetable\n3. Exit\nEnter choice (1-3): ")
    
    if choice == "1":
        delete_all_timetables()
    elif choice == "2":
        delete_specific_timetable()
    elif choice == "3":
        print("Exiting...")
    else:
        print("Invalid choice.")

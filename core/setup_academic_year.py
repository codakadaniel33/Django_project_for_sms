#!/usr/bin/env python
"""
Simple script to set up initial academic year and update existing marks.
Run this after applying migrations to set up academic year functionality.
"""
import os
import sys
import django
from datetime import date

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from academics.models import AcademicYear, Marks

def setup_academic_year():
    """Create initial academic year and update existing marks."""
    
    # Generate 20 academic years starting from current year
    print("📅 Generating academic years...")
    AcademicYear.generate_years(20)
    print("✓ Generated 20 academic years")
    
    # Get or create current academic year
    academic_year = AcademicYear.get_or_create_current_year()
    print(f"✓ Current academic year: {academic_year.year}")
    
    # Update existing marks that don't have an academic year
    marks_without_year = Marks.objects.filter(academic_year__isnull=True)
    count = marks_without_year.count()
    
    if count > 0:
        marks_without_year.update(academic_year=academic_year)
        print(f"✓ Updated {count} existing marks with academic year {academic_year.year}")
    else:
        print(f"✓ All marks already have academic year assigned")
    
    print(f"\n🎓 Academic year setup complete!")
    print(f"Current academic year: {academic_year.year}")
    print(f"Available years: {AcademicYear.objects.count()} academic years")
    print(f"You can now manage academic years through the Django admin interface.")

if __name__ == '__main__':
    setup_academic_year()

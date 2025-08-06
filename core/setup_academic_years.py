#!/usr/bin/env python
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from academics.models import AcademicYear

print("Setting up Academic Years...")

# Generate academic years
AcademicYear.generate_years(count=5)

# Display created years
years = AcademicYear.objects.all().order_by('start_date')
print(f"Created {years.count()} academic years:")
for year in years:
    current_status = " (CURRENT)" if year.is_current else ""
    print(f"  - {year.year}{current_status}")

print("Academic years setup complete!")

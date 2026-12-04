from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


DEMO_DEVICES = (
    ("RTR-101", "Chennai Core Router", "Router", "10.10.1.1", "Online", "Chennai"),
    ("RTR-102", "Bengaluru Edge Router", "Router", "10.10.2.1", "Online", "Bengaluru"),
    ("RTR-103", "Hyderabad Branch Router", "Router", "10.10.3.1", "Offline", "Hyderabad"),
    ("RTR-104", "Coimbatore WAN Router", "Router", "10.10.4.1", "Online", "Coimbatore"),
    ("RTR-105", "Mumbai Gateway Router", "Router", "10.10.5.1", "Online", "Mumbai"),
    ("SWT-201", "Chennai Core Switch", "Switch", "10.20.1.1", "Online", "Chennai"),
    ("SWT-202", "Bengaluru Floor Switch", "Switch", "10.20.2.1", "Online", "Bengaluru"),
    ("SWT-203", "Hyderabad Access Switch", "Switch", "10.20.3.1", "Online", "Hyderabad"),
    ("SWT-204", "Coimbatore Lab Switch", "Switch", "10.20.4.1", "Offline", "Coimbatore"),
    ("SWT-205", "Mumbai Branch Switch", "Switch", "10.20.5.1", "Online", "Mumbai"),
    ("SRV-301", "Chennai Application Server", "Server", "10.30.1.1", "Online", "Chennai"),
    ("SRV-302", "Bengaluru Database Server", "Server", "10.30.2.1", "Offline", "Bengaluru"),
    ("SRV-303", "Hyderabad File Server", "Server", "10.30.3.1", "Online", "Hyderabad"),
    ("SRV-304", "Coimbatore Backup Server", "Server", "10.30.4.1", "Online", "Coimbatore"),
    ("SRV-305", "Mumbai Monitoring Server", "Server", "10.30.5.1", "Offline", "Mumbai"),
)


class Command(BaseCommand):
    help = "Add 15 demo devices without changing existing device records."

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0
        for device_id, name, device_type, ip, status, location in DEMO_DEVICES:
            _, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    "device_name": name,
                    "device_type": device_type,
                    "ip_address": ip,
                    "status": status,
                    "location": location,
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1
        self.stdout.write(
            self.style.SUCCESS(
                f"Created: {created_count}; existing: {existing_count}; "
                f"current total: {Device.objects.count()}."
            )
        )

from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


class DeviceModelAdminTests(TestCase):
    def setUp(self):
        self.device = Device.objects.create(
            device_id="RTR-001",
            device_name="Core Router",
            device_type=Device.DeviceType.ROUTER,
            ip_address="192.168.10.1",
            location="Chennai",
        )

    def test_default_and_string_representation(self):
        self.assertEqual(self.device.status, Device.Status.ONLINE)
        self.assertEqual(str(self.device), "RTR-001 - Core Router")
        self.assertIsNotNone(self.device.created_at)

    def test_device_id_is_unique(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(
                device_id="RTR-001",
                device_name="Another Router",
                device_type=Device.DeviceType.ROUTER,
                ip_address="192.168.10.2",
                location="Mumbai",
            )

    def test_admin_registration_and_configuration(self):
        self.assertIsInstance(admin.site._registry[Device], DeviceAdmin)
        device_admin = admin.site._registry[Device]
        self.assertEqual(device_admin.search_fields, ("device_id", "device_name", "ip_address"))
        self.assertEqual(device_admin.list_filter, ("device_type", "status"))
        self.assertEqual(device_admin.ordering, ("device_id",))


class DashboardInventoryTests(TestCase):
    def setUp(self):
        Device.objects.create(
            device_id="RTR-001", device_name="Core Router", device_type="Router",
            ip_address="192.168.10.1", status="Online", location="Chennai",
        )
        Device.objects.create(
            device_id="SW-002", device_name="Floor Switch", device_type="Switch",
            ip_address="10.0.0.2", status="Offline", location="Mumbai",
        )
        Device.objects.create(
            device_id="SRV-003", device_name="Core Server", device_type="Server",
            ip_address="172.16.0.3", status="Online", location="Chennai",
        )

    def test_dashboard_totals_and_add_device_link(self):
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["totals"],
            {"total": 3, "online": 2, "offline": 1, "locations": 2},
        )
        self.assertContains(response, reverse("admin:devices_device_add"))

    def test_inventory_lists_fields_and_admin_link(self):
        response = self.client.get(reverse("devices:device_list"))
        for value in ("RTR-001", "Core Router", "192.168.10.1", "Chennai", "Online"):
            self.assertContains(response, value)
        self.assertContains(response, reverse("admin:devices_device_add"))
        self.assertEqual(len(response.context["devices"]), 3)

    def test_search_fields_and_combined_filters(self):
        url = reverse("devices:device_list")
        for term in ("core router", "RTR-001", "192.168.10.1", "chennai"):
            with self.subTest(search=term):
                response = self.client.get(url, {"search": term})
                self.assertContains(response, "Core Router")
                self.assertNotContains(response, "Floor Switch")
        response = self.client.get(
            url, {"search": "switch", "device_type": "Switch", "status": "Offline"}
        )
        self.assertContains(response, "Floor Switch")
        self.assertNotContains(response, "Core Router")
        self.assertContains(response, 'value="switch"')
        self.assertContains(response, 'value="Offline" selected')

    def test_empty_and_no_match_states(self):
        response = self.client.get(reverse("devices:device_list"), {"search": "no match"})
        self.assertContains(response, "No devices found")
        self.assertContains(response, "Try another search")
        Device.objects.all().delete()
        response = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(
            response.context["totals"],
            {"total": 0, "online": 0, "offline": 0, "locations": 0},
        )
        response = self.client.get(reverse("devices:device_list"))
        self.assertContains(response, "There are no devices in the inventory yet")


class SeedDevicesTests(TestCase):
    def run_seed(self):
        output = StringIO()
        call_command("seed_devices", stdout=output)
        return output.getvalue()

    def test_seed_counts_and_repeatability(self):
        self.assertIn("Created: 15; existing: 0; current total: 15.", self.run_seed())
        self.assertIn("Created: 0; existing: 15; current total: 15.", self.run_seed())
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
        self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
        self.assertEqual(Device.objects.values("location").distinct().count(), 5)
        for device_type in Device.DeviceType.values:
            self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)
        dashboard = self.client.get(reverse("devices:dashboard"))
        self.assertEqual(
            dashboard.context["totals"],
            {"total": 15, "online": 11, "offline": 4, "locations": 5},
        )
        response = self.client.get(
            reverse("devices:device_list"),
            {"device_type": "Router", "status": "Offline"},
        )
        self.assertEqual(list(response.context["devices"].values_list("device_id", flat=True)), ["RTR-103"])

    def test_seed_preserves_existing_and_unrelated_learner_records(self):
        original = Device.objects.create(
            device_id="RTR-101", device_name="Learner's router", device_type="Server",
            ip_address="192.168.9.9", status="Offline", location="Delhi",
        )
        Device.objects.create(
            device_id="OTHER-1", device_name="Learner device", device_type="Switch",
            ip_address="192.168.9.10", status="Online", location="Delhi",
        )
        self.assertIn("Created: 14; existing: 1; current total: 16.", self.run_seed())
        original.refresh_from_db()
        self.assertEqual(original.device_name, "Learner's router")
        self.assertEqual(original.device_type, "Server")
        self.assertEqual(original.ip_address, "192.168.9.9")
        self.assertEqual(original.status, "Offline")
        self.assertEqual(original.location, "Delhi")
        self.assertTrue(Device.objects.filter(device_id="OTHER-1").exists())


class AdminWorkflowTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="isolated-test-admin", is_staff=True, is_superuser=True
        )
        self.client.force_login(user)
        self.router = Device.objects.create(
            device_id="RTR-900", device_name="Admin Router", device_type="Router",
            ip_address="10.99.0.1", status="Offline", location="Chennai",
        )
        Device.objects.create(
            device_id="SW-900", device_name="Admin Switch", device_type="Switch",
            ip_address="10.99.0.2", status="Online", location="Mumbai",
        )

    def test_admin_lists_add_change_search_and_filters(self):
        index = self.client.get(reverse("admin:index"))
        self.assertContains(index, reverse("admin:devices_device_add"))
        self.assertContains(index, reverse("admin:devices_device_changelist"))
        listing = reverse("admin:devices_device_changelist")
        response = self.client.get(listing, {"q": "RTR-900"})
        self.assertContains(response, "Admin Router")
        self.assertNotContains(response, "Admin Switch")
        response = self.client.get(listing, {"device_type__exact": "Router", "status__exact": "Offline"})
        self.assertContains(response, "Admin Router")
        self.assertNotContains(response, "Admin Switch")
        self.assertEqual(self.client.get(reverse("admin:devices_device_add")).status_code, 200)
        self.assertEqual(
            self.client.get(reverse("admin:devices_device_change", args=[self.router.pk])).status_code,
            200,
        )

    def test_admin_create_change_and_delete(self):
        data = {
            "device_id": "SRV-999", "device_name": "Test Server",
            "device_type": "Server", "ip_address": "10.99.0.3",
            "status": "Online", "location": "Chennai",
        }
        response = self.client.post(reverse("admin:devices_device_add"), data)
        self.assertEqual(response.status_code, 302)
        device = Device.objects.get(device_id="SRV-999")
        data["device_name"] = "Updated Test Server"
        response = self.client.post(reverse("admin:devices_device_change", args=[device.pk]), data)
        self.assertEqual(response.status_code, 302)
        device.refresh_from_db()
        self.assertEqual(device.device_name, "Updated Test Server")
        response = self.client.post(
            reverse("admin:devices_device_delete", args=[device.pk]), {"post": "yes"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Device.objects.filter(pk=device.pk).exists())

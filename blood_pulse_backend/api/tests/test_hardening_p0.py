from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from api.models import ExecutiveMember, HealthAccessory, LocalClub


class HardeningP0H1Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username='h1_admin', password='StrongPassword123!', is_staff=True
        )
        self.user = User.objects.create_user(
            username='h1_user', password='StrongPassword123!', is_staff=False
        )
        self.accessory = HealthAccessory.objects.create(
            name_en='Pulse Oximeter',
            category='monitoring',
            price_range_text='৳1,200 - ৳1,800',
            display_order=1,
            is_active=True,
        )
        self.club = LocalClub.objects.create(
            name='H1 Test Club',
            description='Club for H1 test',
            president_name='President',
            contact_number='01711111111',
        )
        self.member = ExecutiveMember.objects.create(
            club=self.club,
            name='Exec One',
            designation='President',
            phone_number='01711111112',
        )

    def test_health_accessory_public_read_and_admin_only_write(self):
        self.assertEqual(self.client.get('/api/health-accessories/').status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.get(f'/api/health-accessories/{self.accessory.id}/').status_code,
            status.HTTP_200_OK,
        )

        payload = {'name_en': 'Thermometer', 'category': 'monitoring', 'price_range_text': '৳500', 'display_order': 2}
        self.assertIn(
            self.client.post('/api/health-accessories/', payload, format='json').status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
        self.assertIn(
            self.client.patch(
                f'/api/health-accessories/{self.accessory.id}/',
                {'name_en': 'Hacked'},
                format='json',
            ).status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
        self.assertIn(
            self.client.delete(f'/api/health-accessories/{self.accessory.id}/').status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

        self.client.force_authenticate(user=self.user)
        self.assertEqual(
            self.client.post('/api/health-accessories/', payload, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.admin)
        self.assertEqual(
            self.client.patch(
                f'/api/health-accessories/{self.accessory.id}/',
                {'name_en': 'Updated Oximeter'},
                format='json',
            ).status_code,
            status.HTTP_200_OK,
        )

    def test_executive_member_public_read_and_admin_only_write(self):
        self.assertEqual(self.client.get('/api/executive-members/').status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.get(f'/api/executive-members/{self.member.id}/').status_code,
            status.HTTP_200_OK,
        )

        payload = {
            'club': self.club.id,
            'name': 'New Exec',
            'designation': 'Secretary',
            'phone_number': '01722222222',
        }
        self.assertIn(
            self.client.post('/api/executive-members/', payload, format='json').status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
        self.assertIn(
            self.client.patch(
                f'/api/executive-members/{self.member.id}/',
                {'name': 'Hacked'},
                format='json',
            ).status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )
        self.assertIn(
            self.client.delete(f'/api/executive-members/{self.member.id}/').status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

        self.client.force_authenticate(user=self.user)
        self.assertEqual(
            self.client.post('/api/executive-members/', payload, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.admin)
        self.assertEqual(
            self.client.post('/api/executive-members/', payload, format='json').status_code,
            status.HTTP_201_CREATED,
        )


class HardeningP0H2Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='h2_user', password='StrongPassword123!'
        )

    def test_bulk_dispatch_routes_removed(self):
        self.client.force_authenticate(user=self.user)
        res1 = self.client.post('/api/emergency/requests/bulk-dispatch/', {}, format='json')
        res2 = self.client.post('/api/emergency/requests/1/bulk-dispatch/', {}, format='json')
        self.assertEqual(res1.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res2.status_code, status.HTTP_404_NOT_FOUND)

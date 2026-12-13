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


class HardeningP0H3Tests(TestCase):
    def setUp(self):
        from api.models import DonorProfile
        self.user = User.objects.create_user(
            username='h3_user_exact',
            email='H3User@Example.com',
            first_name='Rahim',
            last_name='Uddin',
            password='StrongPassword123!',
        )
        DonorProfile.objects.create(
            user=self.user,
            blood_group='O+',
            district='Dhaka',
            phone_number='+8801712345001',
        )

    def test_multifield_backend_allows_only_exact_username_email_phone(self):
        from django.contrib.auth import authenticate
        # Exact username, case-insensitive exact email, and normalized phone succeed
        self.assertEqual(authenticate(username='h3_user_exact', password='StrongPassword123!'), self.user)
        self.assertEqual(authenticate(username='h3user@example.com', password='StrongPassword123!'), self.user)
        self.assertEqual(authenticate(username='01712345001', password='StrongPassword123!'), self.user)

        # Partial username, partial first_name, and first_name must NOT authenticate
        self.assertIsNone(authenticate(username='h3_user', password='StrongPassword123!'))
        self.assertIsNone(authenticate(username='Rah', password='StrongPassword123!'))
        self.assertIsNone(authenticate(username='Rahim', password='StrongPassword123!'))


class HardeningP0H4Tests(TestCase):
    def setUp(self):
        from django.utils import timezone
        from api.models import BloodRequest, DonorProfile, RequestAcceptance
        self.client = APIClient()
        self.req_user = User.objects.create_user(username='h4_req', password='StrongPassword123!')
        self.donor_user = User.objects.create_user(username='h4_donor', password='StrongPassword123!')
        self.donor = DonorProfile.objects.create(
            user=self.donor_user, blood_group='A+', district='Dhaka', phone_number='+8801712345002'
        )
        self.req = BloodRequest.objects.create(
            requester=self.req_user, patient_name='H4 Patient', blood_group='A+', district='Dhaka', status='ACTIVE'
        )
        self.acceptance = RequestAcceptance.objects.create(
            request=self.req,
            donor=self.donor,
            status='ON_THE_WAY',
            last_location_update=timezone.now(),
        )

    def test_x_bypass_throttle_header_ignored_in_journey_location(self):
        from django.test import override_settings
        self.client.force_authenticate(user=self.donor_user)
        with override_settings(IS_TESTING=False, DEBUG=False):
            res = self.client.post(
                f'/api/journeys/{self.acceptance.id}/location/',
                {'lat': 23.8103, 'lng': 90.4125},
                format='json',
                HTTP_X_BYPASS_THROTTLE='1',
            )
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)


class HardeningP0H5Tests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.base_payload = {
            'blood_group': 'O+',
            'district': 'Dhaka',
            'phone_number': '01712345003',
            'full_name': 'H5 Donor',
            'email': 'h5donor@example.com',
        }

    def test_registration_without_password_or_weak_password_returns_400(self):
        # Missing password
        res_missing = self.client.post('/api/donors/', self.base_payload, format='json')
        self.assertEqual(res_missing.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', res_missing.data)

        # Empty password
        empty_payload = dict(self.base_payload, password='')
        res_empty = self.client.post('/api/donors/', empty_payload, format='json')
        self.assertEqual(res_empty.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', res_empty.data)

        # Weak password (fails Django password validation)
        weak_payload = dict(self.base_payload, password='password123')
        res_weak = self.client.post('/api/donors/', weak_payload, format='json')
        self.assertEqual(res_weak.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', res_weak.data)

        # Strong password succeeds
        ok_payload = dict(self.base_payload, password='StrongUniquePassword2026!')
        res_ok = self.client.post('/api/donors/', ok_payload, format='json')
        self.assertEqual(res_ok.status_code, status.HTTP_201_CREATED)

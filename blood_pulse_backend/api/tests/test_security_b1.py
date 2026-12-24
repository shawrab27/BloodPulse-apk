# Copyright (c) 2026 Nasim Uddin Shawrab. All rights reserved.
# Part of the Blood Pulse project — unauthorized copying or distribution prohibited.

from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from api.models import Division, DonorProfile, LocalClub, SocialPost


class LocalClubSecurityMatrixTests(TestCase):
    """Test matrix for LocalClubViewSet (/api/local-clubs/)."""

    def setUp(self):
        self.client = APIClient()
        self.division = Division.objects.create(name='Dhaka')

        self.owner = User.objects.create_user(username='club_owner', password='Password123!')
        self.other_user = User.objects.create_user(username='other_user', password='Password123!')
        self.admin = User.objects.create_user(
            username='club_admin', password='Password123!', is_staff=True, is_superuser=True
        )

        self.club = LocalClub.objects.create(
            name='Dhaka Lifesavers',
            description='Verified club in Dhaka',
            division=self.division,
            president_name='Karim',
            contact_number='+8801711000001',
            total_donors='50',
            active_donors='20',
            contributions='100',
            is_verified=True,
            status=LocalClub.STATUS_APPROVED,
            verified_by_admin=True,
            registered_by=self.owner,
        )

    def test_list_and_retrieve_matrix(self):
        for user in (None, self.other_user, self.owner, self.admin):
            self.client.force_authenticate(user=user)
            res_list = self.client.get('/api/local-clubs/')
            self.assertEqual(res_list.status_code, status.HTTP_200_OK)
            res_detail = self.client.get(f'/api/local-clubs/{self.club.id}/')
            self.assertEqual(res_detail.status_code, status.HTTP_200_OK)

    def test_create_matrix(self):
        payload = {
            'name': 'New Club',
            'description': 'Desc',
            'division': self.division.id,
            'president_name': 'Rahim',
            'contact_number': '+8801711000002',
            'is_verified': True,
        }
        # Anonymous -> 401
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.post('/api/local-clubs/', payload, format='json').status_code, status.HTTP_401_UNAUTHORIZED)

        # Other user -> 403
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.post('/api/local-clubs/', payload, format='json').status_code, status.HTTP_403_FORBIDDEN)

        # Owner (non-admin) -> 403 (must use /api/clubs/register/)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.post('/api/local-clubs/', payload, format='json').status_code, status.HTTP_403_FORBIDDEN)

        # Admin -> 201
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.client.post('/api/local-clubs/', payload, format='json').status_code, status.HTTP_201_CREATED)

    def test_update_matrix_and_readonly_fields(self):
        # Anonymous -> 401
        self.client.force_authenticate(user=None)
        res = self.client.patch(f'/api/local-clubs/{self.club.id}/', {'slogan': 'Anon Edit'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Other user -> 403
        self.client.force_authenticate(user=self.other_user)
        res = self.client.patch(f'/api/local-clubs/{self.club.id}/', {'slogan': 'Hacked'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # Owner -> 200 for editable fields, but protected fields remain unchanged
        self.client.force_authenticate(user=self.owner)
        res = self.client.patch(
            f'/api/local-clubs/{self.club.id}/',
            {
                'slogan': 'Owner Updated Slogan',
                'is_verified': False,
                'status': LocalClub.STATUS_REJECTED,
                'verified_by_admin': False,
                'registered_by': self.other_user.id,
                'total_donors': '9999',
                'active_donors': '8888',
                'contributions': '7777',
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.club.refresh_from_db()
        self.assertEqual(self.club.slogan, 'Owner Updated Slogan')
        self.assertTrue(self.club.is_verified)
        self.assertEqual(self.club.status, LocalClub.STATUS_APPROVED)
        self.assertTrue(self.club.verified_by_admin)
        self.assertEqual(self.club.registered_by_id, self.owner.id)
        self.assertEqual(self.club.total_donors, '50')
        self.assertEqual(self.club.active_donors, '20')
        self.assertEqual(self.club.contributions, '100')

        # Owner PUT -> protected fields still preserved (not reset to model defaults)
        res_put = self.client.put(
            f'/api/local-clubs/{self.club.id}/',
            {
                'name': 'Dhaka Lifesavers',
                'description': 'Updated via PUT',
                'president_name': 'Karim',
                'contact_number': '+8801711000001',
                'is_verified': False,
                'status': LocalClub.STATUS_REJECTED,
                'total_donors': '0',
            },
            format='json',
        )
        self.assertEqual(res_put.status_code, status.HTTP_200_OK)
        self.club.refresh_from_db()
        self.assertEqual(self.club.description, 'Updated via PUT')
        self.assertTrue(self.club.is_verified)
        self.assertEqual(self.club.status, LocalClub.STATUS_APPROVED)
        self.assertEqual(self.club.total_donors, '50')

        # Admin -> 200 and CAN modify admin-only fields
        self.client.force_authenticate(user=self.admin)
        res = self.client.patch(
            f'/api/local-clubs/{self.club.id}/',
            {'total_donors': '75', 'status': LocalClub.STATUS_APPROVED},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.club.refresh_from_db()
        self.assertEqual(self.club.total_donors, '75')

    def test_delete_matrix(self):
        # Anonymous -> 401
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.delete(f'/api/local-clubs/{self.club.id}/').status_code, status.HTTP_401_UNAUTHORIZED)

        # Other user -> 403
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.delete(f'/api/local-clubs/{self.club.id}/').status_code, status.HTTP_403_FORBIDDEN)

        # Owner -> 403 (delete is admin only)
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.delete(f'/api/local-clubs/{self.club.id}/').status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(LocalClub.objects.filter(id=self.club.id).exists())

        # Admin -> 204
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.client.delete(f'/api/local-clubs/{self.club.id}/').status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(LocalClub.objects.filter(id=self.club.id).exists())


class DonorSearchableMatrixTests(TestCase):
    """Test matrix for DonorProfileViewSet (/api/donors/) visibility & permissions."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()

        self.opted_in_user = User.objects.create_user(username='opted_in', password='Password123!')
        self.opted_in_donor = DonorProfile.objects.create(
            user=self.opted_in_user,
            phone_number='+8801711111111',
            blood_group='O+',
            district='Dhaka',
            is_searchable=True,
        )

        self.opted_out_user = User.objects.create_user(username='opted_out', password='Password123!')
        self.opted_out_donor = DonorProfile.objects.create(
            user=self.opted_out_user,
            phone_number='+8801722222222',
            blood_group='A+',
            district='Dhaka',
            is_searchable=False,
        )

        self.other_user = User.objects.create_user(username='viewer', password='Password123!')
        self.admin = User.objects.create_user(
            username='staff_admin', password='Password123!', is_staff=True, is_superuser=True
        )

    def _extract_ids(self, response):
        data = response.json()
        if isinstance(data, dict) and 'results' in data:
            data = data['results']
        return [item['id'] for item in data]

    def test_list_visibility_matrix(self):
        # Anonymous: sees opted-in only
        self.client.force_authenticate(user=None)
        ids = self._extract_ids(self.client.get('/api/donors/'))
        self.assertIn(self.opted_in_donor.id, ids)
        self.assertNotIn(self.opted_out_donor.id, ids)

        # Other user: sees opted-in only
        self.client.force_authenticate(user=self.other_user)
        ids = self._extract_ids(self.client.get('/api/donors/'))
        self.assertIn(self.opted_in_donor.id, ids)
        self.assertNotIn(self.opted_out_donor.id, ids)

        # Owner (opted-out user): keeps access to own record
        self.client.force_authenticate(user=self.opted_out_user)
        ids = self._extract_ids(self.client.get('/api/donors/'))
        self.assertIn(self.opted_in_donor.id, ids)
        self.assertIn(self.opted_out_donor.id, ids)

        # Admin: sees all records
        self.client.force_authenticate(user=self.admin)
        ids = self._extract_ids(self.client.get('/api/donors/'))
        self.assertIn(self.opted_in_donor.id, ids)
        self.assertIn(self.opted_out_donor.id, ids)

    def test_retrieve_visibility_matrix(self):
        # Anonymous -> 404 on opted-out, 200 on opted-in
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(f'/api/donors/{self.opted_out_donor.id}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(f'/api/donors/{self.opted_in_donor.id}/').status_code, status.HTTP_200_OK)

        # Other user -> 404 on opted-out, 200 on opted-in
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.get(f'/api/donors/{self.opted_out_donor.id}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(f'/api/donors/{self.opted_in_donor.id}/').status_code, status.HTTP_200_OK)

        # Owner -> 200 on own opted-out record
        self.client.force_authenticate(user=self.opted_out_user)
        self.assertEqual(self.client.get(f'/api/donors/{self.opted_out_donor.id}/').status_code, status.HTTP_200_OK)

        # Admin -> 200 on opted-out record
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.client.get(f'/api/donors/{self.opted_out_donor.id}/').status_code, status.HTTP_200_OK)

    def test_create_update_delete_matrix(self):
        # Anonymous create -> 201
        self.client.force_authenticate(user=None)
        res_create = self.client.post(
            '/api/donors/',
            {
                'phone_number': '+8801733333333',
                'password': 'StrongPassword123!',
                'blood_group': 'B+',
                'district': 'Dhaka',
                'full_name': 'New Donor',
            },
            format='json',
        )
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)

        # Update: anonymous -> 401, other -> 403, owner -> 200, admin -> 200
        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.patch(f'/api/donors/{self.opted_in_donor.id}/', {'bio': 'Anon'}, format='json').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(
            self.client.patch(f'/api/donors/{self.opted_in_donor.id}/', {'bio': 'Other'}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.opted_in_user)
        self.assertEqual(
            self.client.patch(f'/api/donors/{self.opted_in_donor.id}/', {'bio': 'Owner'}, format='json').status_code,
            status.HTTP_200_OK,
        )
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(
            self.client.patch(f'/api/donors/{self.opted_in_donor.id}/', {'bio': 'Admin'}, format='json').status_code,
            status.HTTP_200_OK,
        )

        # Delete: anonymous -> 401, other -> 403, owner -> 204, admin -> 204
        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.delete(f'/api/donors/{self.opted_in_donor.id}/').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(
            self.client.delete(f'/api/donors/{self.opted_in_donor.id}/').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.opted_in_user)
        self.assertEqual(
            self.client.delete(f'/api/donors/{self.opted_in_donor.id}/').status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(
            self.client.delete(f'/api/donors/{self.opted_out_donor.id}/').status_code,
            status.HTTP_204_NO_CONTENT,
        )


class AuthSocialAndThrottleTests(TestCase):
    """Tests for BasicAuth removal, SocialPost auth, and club/donor throttles."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(username='social_user', password='Password123!')
        self.donor = DonorProfile.objects.create(
            user=self.user, phone_number='+8801744444444', blood_group='O+', district='Dhaka'
        )
        self.post = SocialPost.objects.create(author=self.donor, text_content='Test post')
        self.division = Division.objects.create(name='Dhaka')

    def test_basic_authentication_removed(self):
        auth_classes = settings.REST_FRAMEWORK.get('DEFAULT_AUTHENTICATION_CLASSES', ())
        self.assertNotIn('rest_framework.authentication.BasicAuthentication', auth_classes)

    def test_social_post_interactions_require_login(self):
        self.client.force_authenticate(user=None)
        # GET comments remains public
        self.assertEqual(self.client.get(f'/api/posts/{self.post.id}/comments/').status_code, status.HTTP_200_OK)
        # POST comment, like, repost require login
        self.assertEqual(
            self.client.post(f'/api/posts/{self.post.id}/comments/', {'text': 'Anon'}, format='json').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(self.client.post(f'/api/posts/{self.post.id}/like/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.post(f'/api/posts/{self.post.id}/repost/').status_code, status.HTTP_401_UNAUTHORIZED)

        # Authenticated works
        self.client.force_authenticate(user=self.user)
        self.assertEqual(
            self.client.post(f'/api/posts/{self.post.id}/comments/', {'text': 'Hello'}, format='json').status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(self.client.post(f'/api/posts/{self.post.id}/like/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.post(f'/api/posts/{self.post.id}/repost/').status_code, status.HTTP_201_CREATED)

    def test_club_register_rate_limit_5_per_hour(self):
        self.client.force_authenticate(user=None)
        payload = {
            'name': 'Spam Club',
            'description': 'Desc',
            'division': self.division.id,
            'president_name': 'Pres',
            'contact_number': '+8801755555555',
            'agree_to_publish': True,
        }
        for i in range(5):
            payload['name'] = f'Club {i}'
            res = self.client.post('/api/clubs/register/', payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        res_6 = self.client.post('/api/clubs/register/', payload, format='json')
        self.assertEqual(res_6.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_anonymous_donor_create_rate_limit_10_per_min(self):
        self.client.force_authenticate(user=None)
        for i in range(10):
            res = self.client.post(
                '/api/donors/',
                {
                    'phone_number': f'+88017666666{i:02d}',
                    'password': 'StrongPassword123!',
                    'blood_group': 'O+',
                    'district': 'Dhaka',
                },
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        res_11 = self.client.post(
            '/api/donors/',
            {
                'phone_number': '+8801766666699',
                'password': 'StrongPassword123!',
                'blood_group': 'O+',
                'district': 'Dhaka',
            },
            format='json',
        )
        self.assertEqual(res_11.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

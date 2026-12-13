from types import SimpleNamespace
from django.test import SimpleTestCase

from api.serializers import ExecutiveMemberSerializer


class ExecutiveMemberSerializerPhoneTests(SimpleTestCase):
    def setUp(self):
        self.serializer = ExecutiveMemberSerializer()
        self.phone = '+8801712345678'

    def test_phone_returned_when_all_three_flags_true(self):
        obj = SimpleNamespace(
            phone_number=self.phone,
            show_contact=True,
            verified_by_admin=True,
            consent_to_publish=True,
        )
        self.assertEqual(self.serializer.get_phone_number(obj), self.phone)

    def test_phone_hidden_when_show_contact_false(self):
        obj = SimpleNamespace(
            phone_number=self.phone,
            show_contact=False,
            verified_by_admin=True,
            consent_to_publish=True,
        )
        self.assertEqual(self.serializer.get_phone_number(obj), '')

    def test_phone_hidden_when_verified_by_admin_false(self):
        obj = SimpleNamespace(
            phone_number=self.phone,
            show_contact=True,
            verified_by_admin=False,
            consent_to_publish=True,
        )
        self.assertEqual(self.serializer.get_phone_number(obj), '')

    def test_phone_hidden_when_consent_to_publish_false(self):
        obj = SimpleNamespace(
            phone_number=self.phone,
            show_contact=True,
            verified_by_admin=True,
            consent_to_publish=False,
        )
        self.assertEqual(self.serializer.get_phone_number(obj), '')

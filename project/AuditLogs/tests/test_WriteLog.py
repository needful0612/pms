from django.test import TestCase
from datetime import datetime

from Authentication.models import CustomUser
from AuditLogs.models import Log
from AuditLogs.services import write_log

class test_WriteLog(TestCase):

    def setUp(self):
        self.user = CustomUser.objects.create(
            username="eason",
            email="eason@example.com",
            password="supersecretpasswordomgyouarenotgonnaguessit",
            name="eason"
        )

        self.ip = "192.168.1.1"
        self.category = "AUTH"
        self.action = "LOGIN"
        self.status = "SUCCESS"
        self.details = "logged in at now"
    
    def test_write_log_success(self):
        result = write_log(self.user, self.ip, self.category, self.action, self.status, self.details)
        self.assertTrue(result)
        
        log_entry = Log.objects.first()
        self.assertIsNotNone(log_entry)
        self.assertEqual(log_entry.user, self.user)
        self.assertEqual(log_entry.ip, self.ip)
        self.assertEqual(log_entry.category, self.category)
        self.assertEqual(log_entry.action, self.action)
        self.assertEqual(log_entry.status, self.status)
        self.assertEqual(log_entry.details, self.details)

    def test_write_log_without_user(self):
        result = write_log(None, self.ip, self.category, self.action, self.status, self.details)
        self.assertTrue(result)
        
        log_entry = Log.objects.first()
        self.assertIsNotNone(log_entry)
        self.assertEqual(log_entry.user, None)
        self.assertEqual(log_entry.ip, self.ip)
        self.assertEqual(log_entry.category, self.category)
        self.assertEqual(log_entry.action, self.action)
        self.assertEqual(log_entry.status, self.status)
        self.assertEqual(log_entry.details, self.details)
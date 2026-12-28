"""Regression checks that need no printer or firmware files."""
from unittest import TestCase,main
from unittest.mock import patch
from urllib.error import HTTPError
import sys
sys.path.insert(0,"package/files")
import service

class Startup(TestCase):
    def ready(self,replies):
        with patch.object(service,'pids',return_value=[123]),patch.object(service,'same',return_value=True),patch.object(service,'note'),patch.object(service.time,'sleep'),patch.object(service,'idle',side_effect=replies):
            return service.wait_ready()
    def test_boot(self):
        self.assertEqual(self.ready([HTTPError('local',404,'Not Found',{},None),True]),[123])
    def test_busy(self):
        self.assertEqual(self.ready([False]),[])
    def test_guard(self):
        with patch.object(service,'digest',return_value=service.STOCK):
            self.assertTrue(service.supported('2.2.0',service.BUILD,b''))
            self.assertFalse(service.supported('2.2.0','new build',b''))
            self.assertFalse(service.supported('2.3.0',service.BUILD,b''))
        self.assertFalse(service.supported('2.2.0',service.BUILD,b'changed'))

if __name__=='__main__':main()

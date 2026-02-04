"""
Test-Datei für das Diagnose Tool
Zeigt wie die Komponenten verwendet werden
"""

import unittest
import sys
import os

# Füge das Verzeichnis zum Path hinzu
sys.path.insert(0, os.path.dirname(__file__))

from validators import (
    InputValidator, NetworkValidator, SecurityValidator,
    ResultValidator, ConfigValidator, ValidationError
)
from utils import (
    Config, FileManager, ReportGenerator, StringFormatter,
    SystemUtils, CacheManager
)


class TestInputValidator(unittest.TestCase):
    """Tests für InputValidator"""
    
    def test_validate_ip_address_valid(self):
        """Test gültige IP-Adresse"""
        self.assertTrue(InputValidator.validate_ip_address("192.168.1.1"))
        self.assertTrue(InputValidator.validate_ip_address("127.0.0.1"))
        self.assertTrue(InputValidator.validate_ip_address("8.8.8.8"))
    
    def test_validate_ip_address_invalid(self):
        """Test ungültige IP-Adresse"""
        self.assertFalse(InputValidator.validate_ip_address("256.256.256.256"))
        self.assertFalse(InputValidator.validate_ip_address("192.168.1"))
        self.assertFalse(InputValidator.validate_ip_address("invalid"))
    
    def test_validate_port(self):
        """Test Port-Validierung"""
        self.assertTrue(InputValidator.validate_port("22"))
        self.assertTrue(InputValidator.validate_port("80"))
        self.assertTrue(InputValidator.validate_port("65535"))
        self.assertFalse(InputValidator.validate_port("0"))
        self.assertFalse(InputValidator.validate_port("65536"))
    
    def test_validate_hostname(self):
        """Test Hostname-Validierung"""
        self.assertTrue(InputValidator.validate_hostname("localhost"))
        self.assertTrue(InputValidator.validate_hostname("example.com"))
        self.assertTrue(InputValidator.validate_hostname("my-server-01"))


class TestStringFormatter(unittest.TestCase):
    """Tests für StringFormatter"""
    
    def test_format_bytes(self):
        """Test Bytes-Formatierung"""
        self.assertEqual(StringFormatter.format_bytes(512), "512.00 B")
        self.assertEqual(StringFormatter.format_bytes(1024), "1.00 KB")
        self.assertEqual(StringFormatter.format_bytes(1024*1024), "1.00 MB")
    
    def test_format_percentage(self):
        """Test Prozent-Formatierung"""
        self.assertEqual(StringFormatter.format_percentage(50), "50.0%")
        self.assertEqual(StringFormatter.format_percentage(0), "0.0%")
        self.assertEqual(StringFormatter.format_percentage(100), "100.0%")
    
    def test_create_progress_bar(self):
        """Test Progress-Bar"""
        result = StringFormatter.create_progress_bar(50)
        self.assertIn("█", result)
        self.assertIn("░", result)
        self.assertIn("50%", result)


class TestFileManager(unittest.TestCase):
    """Tests für FileManager"""
    
    def setUp(self):
        """Setup für Tests"""
        self.test_file = "test_config.json"
    
    def tearDown(self):
        """Cleanup nach Tests"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_write_and_read_json(self):
        """Test JSON schreiben und lesen"""
        test_data = {"key": "value", "number": 42}
        
        # Schreibe
        success = FileManager.write_json(self.test_file, test_data)
        self.assertTrue(success)
        
        # Lese
        loaded = FileManager.read_json(self.test_file)
        self.assertEqual(loaded, test_data)


class TestSystemUtils(unittest.TestCase):
    """Tests für SystemUtils"""
    
    def test_get_system_info_dict(self):
        """Test System-Info-Sammlung"""
        info = SystemUtils.get_system_info_dict()
        
        self.assertIn('system', info)
        self.assertIn('release', info)
        self.assertIn('processor', info)
        self.assertIn('hostname', info)
    
    def test_is_admin(self):
        """Test Admin-Check"""
        is_admin = SystemUtils.is_admin()
        self.assertIsInstance(is_admin, bool)


class TestConfigValidator(unittest.TestCase):
    """Tests für ConfigValidator"""
    
    def test_validate_settings_valid(self):
        """Test gültige Einstellungen"""
        settings = {
            'theme': 'light',
            'auto_save': True,
            'notifications': True
        }
        
        is_valid, errors = ConfigValidator.validate_settings(settings)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
    
    def test_validate_settings_invalid(self):
        """Test ungültige Einstellungen"""
        settings = {'theme': 'light'}
        
        is_valid, errors = ConfigValidator.validate_settings(settings)
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)


if __name__ == '__main__':
    # Tests ausführen
    unittest.main(verbosity=2)

import unittest
import sys
import types
from unittest.mock import patch
import win10_report as report

def example():
    return {"schema": 1, "os": "Windows", "release": "22H2", "build": "10.0.19045",
            "edition": "Professional", "architecture": "AMD64", "logical_cpus": 8}

class ReportTests(unittest.TestCase):
    def test_compare_identical(self):
        self.assertEqual(report.compare(example(), example()), {})

    def test_compare_only_changes(self):
        before = example()
        after = dict(before, logical_cpus=16)
        self.assertEqual(report.compare(before, after), {"logical_cpus": {"before": 8, "after": 16}})
        self.assertEqual(before["logical_cpus"], 8)

    def test_schema_validation(self):
        for invalid in [None, dict(example(), schema=2), dict(example(), logical_cpus=False),
                        dict(example(), hostname="private"), dict(example(), edition=10)]:
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    report.validate(invalid)

    def test_windows_inventory_fixture(self):
        class Key:
            def __enter__(self):
                return self
            def __exit__(self, *exc):
                return False
        fake = types.SimpleNamespace(HKEY_LOCAL_MACHINE=1, KEY_READ=2, KEY_WOW64_64KEY=4,
            OpenKey=lambda *args: Key(),
            QueryValueEx=lambda key, name: ({"EditionID": "Professional", "DisplayVersion": "22H2"}[name], 1))
        with patch.dict(sys.modules, {"winreg": fake}), patch.object(report.platform, "system", return_value="Windows"), patch.object(report.platform, "release", return_value="10"), patch.object(report.platform, "version", return_value="10.0.19045"), patch.object(report.platform, "machine", return_value="AMD64"), patch.object(report.os, "cpu_count", return_value=8):
            self.assertEqual(report.snapshot(), example())

    def test_non_windows_fails_closed(self):
        with patch.object(report.platform, "system", return_value="Linux"):
            with self.assertRaises(RuntimeError):
                report.snapshot()

if __name__ == "__main__":
    unittest.main()

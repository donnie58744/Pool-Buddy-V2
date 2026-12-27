import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.WaterProbeDriver import ConfigDriver, WaterProbeDriver


class WaterProbeTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.devices = Path(directory.name)
        root = patch.object(WaterProbeDriver, 'base_dir', self.devices, create=True)
        root.start()
        self.addCleanup(root.stop)

    def probe(self, name):
        device = self.devices / name
        device.mkdir()
        (device / 'w1_slave').write_text('crc YES\nt=18500\n')
        return device

    def driver(self, settings):
        with patch.object(ConfigDriver, 'getConfig', return_value=settings):
            return WaterProbeDriver()

    def test_new_installation_reads_single_probe(self):
        probe = self.probe('28-000001')
        (self.devices / 'w1_bus_master1').mkdir()
        (self.devices / '28-incomplete').mkdir()
        driver = self.driver({})
        self.assertEqual(driver.device_path, str(probe))
        self.assertEqual(driver.read_temp()[0], 18.5)

    def test_replacement_probe(self):
        probe = self.probe('28-000002')
        driver = self.driver({'WaterSensorLocation': '28-000001'})
        self.assertEqual(driver.device_path, str(probe))

    def test_explicit_choice_among_probes(self):
        self.probe('28-000001')
        selected = self.probe('28-000002')
        for location in (selected.name, str(selected)):
            driver = self.driver({'WaterSensorLocation': location})
            self.assertEqual(driver.device_path, str(selected))

    def test_no_arbitrary_selection(self):
        self.probe('28-000001')
        self.probe('28-000002')
        for location in ('', '28-*', '28-missing'):
            driver = self.driver({'WaterSensorLocation': location})
            self.assertFalse(driver.device_path)

    def test_no_probe_does_not_open_a_file(self):
        driver = self.driver(False)
        with patch('builtins.open') as open_file:
            self.assertIsNone(driver.read_temp())
            open_file.assert_not_called()

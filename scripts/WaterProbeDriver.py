from fnmatch import fnmatchcase
from pathlib import Path

from scripts import DEFAULT
from scripts.ConfigDriver import ConfigDriver
from scripts.CustomTerminal import PrintColor


class WaterProbeDriver():
    base_dir = Path('/sys/bus/w1/devices')

    def __init__(self):
        settings = ConfigDriver(jsonFile=DEFAULT.configFilePath).getConfig() or {}
        location = settings.get('WaterSensorLocation') or ''
        self.device_path = self.find_probe(location)

    def find_probe(self, location):
        """Prefer the configured probe, or discover a single DS18B20."""
        devices = [p.parent for p in self.base_dir.glob('*/w1_slave') if p.is_file()]
        pattern = Path(location).name
        matches = [p for p in devices if fnmatchcase(p.name, pattern)]
        if not matches:
            matches = [p for p in devices if p.name.startswith('28-')]
        if len(matches) == 1:
            return str(matches[0])
        if matches:
            PrintColor.red('Multiple water probes found. Set WaterSensorLocation.')
        else:
            PrintColor.red('Cannot find water probe')
        return ''

    def read_temp_raw(self):
        try:
            with open(self.device_path + '/w1_slave', 'r') as f:
                valid, temp = f.readlines()
            return valid, temp
        except Exception as e:
            PrintColor.yellow('Water Probe Error: ' + str(e))
            pass

    def read_temp(self):
        if not self.device_path:
            return None
        try:
            valid, temp = self.read_temp_raw()

            while 'YES' not in valid:
                valid, temp = self.read_temp_raw()

            pos = temp.index('t=')
            if pos != -1:
                # read the temperature .
                temp_string = temp[pos + 2:]
                temp_c = float(temp_string) / 1000.0
                temp_f = temp_c * (9.0 / 5.0) + 32.0
                return temp_c, temp_f + 3.5
        except Exception as e:
            PrintColor.yellow('Water Probe Error: ' + str(e))
            pass

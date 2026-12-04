import os

try:
    import ConfigParser as configparser
except ImportError:
    import configparser


class DetectorConfig:
    """BSSの検出器名とZOOのカバー使用許可を読み取る。"""

    UNKNOWN = "UNKNOWN"

    def __init__(self, bss_config, beamline_ini):
        self.bss_config = bss_config
        self.beamline_ini = beamline_ini

    def getDetectorModels(self):
        models = []
        in_detector_block = False
        try:
            with open(self.bss_config, "r") as ifile:
                for raw_line in ifile:
                    line = raw_line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line == "_detector_begin:":
                        in_detector_block = True
                        continue
                    if line == "_detector_end:":
                        in_detector_block = False
                        continue
                    if in_detector_block and line.startswith("_Name:"):
                        models.append(line.split(":", 1)[1].strip())
        except IOError:
            return []
        return models

    def getDetectorModel(self):
        models = self.getDetectorModels()
        if len(models) != 1 or not models[0]:
            return self.UNKNOWN
        return models[0]

    def isCoverScanEnabled(self):
        """明示的なboolean trueの場合だけTrueを返す。"""
        if not os.path.isfile(self.beamline_ini):
            return False

        config = configparser.ConfigParser()
        try:
            if not config.read(self.beamline_ini):
                return False
            return config.getboolean("detector", "cover_scan_enabled")
        except (configparser.Error, ValueError):
            return False

    def decideCoverScan(self, requested):
        """(カバー指示を出すか, 検出器名, warning理由)を返す。"""
        detector_model = self.getDetectorModel()
        if not requested:
            return False, detector_model, None
        if detector_model == self.UNKNOWN:
            return False, detector_model, "active detector name is not unique"
        if not self.isCoverScanEnabled():
            return False, detector_model, "cover_scan_enabled is not true"
        return True, detector_model, None

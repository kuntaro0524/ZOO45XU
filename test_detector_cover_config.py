#!/usr/bin/env python
import os
import shutil
import sys
import tempfile
import unittest

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT_DIR, "Libs"))
sys.path.insert(0, ROOT_DIR)

import DetectorConfig
import RasterSchedule


COVER_LINE = "Raster Close Cover Flag: 1"


class DetectorCoverConfigTest(unittest.TestCase):
    def setUp(self):
        self.workdir = tempfile.mkdtemp()
        self.bss_config = os.path.join(self.workdir, "bss.config")
        self.beamline_ini = os.path.join(self.workdir, "beamline.ini")
        baseline_path = os.path.join(
            ROOT_DIR, "testdata", "ZOO45XU-008-raster-no-cover.sch")
        with open(baseline_path, "r") as ifile:
            self.baseline_schedule = ifile.read()
        self.baseline_schedule = self.baseline_schedule.replace(
            "<TWO_SPACES>", "  ").replace("<SPACE>", "")

    def tearDown(self):
        shutil.rmtree(self.workdir)

    def write(self, path, contents):
        with open(path, "w") as ofile:
            ofile.write(contents)

    def makeConfig(self):
        return DetectorConfig.DetectorConfig(
            self.bss_config, self.beamline_ini)

    def writeBssConfig(self, models):
        lines = []
        for model in models:
            lines.extend([
                "_detector_begin:\n",
                "_Name:%s\n" % model,
                "_detector_end:\n",
            ])
        self.write(self.bss_config, "".join(lines))

    def writeBeamlineIni(self, value):
        self.write(
            self.beamline_ini,
            "[detector]\ncover_scan_enabled = %s\n" % value)

    def makeSchedule(self, cover_enabled):
        rs = RasterSchedule.RasterSchedule()
        rs.setBeamsizeIndex(2)
        rs.setTrans(10.0)
        rs.setWL(1.0)
        rs.setROIindex(1)
        rs.setPrefix("ZOO45XU-008")
        rs.setCL(300.0)
        rs.setImgDire("/tmp/ZOO45XU-008/")
        rs.setStartPhi(10.0, stepphi=0.1)
        rs.setMode("2D")
        rs.setVstep(0.02)
        rs.setHstep(0.02)
        rs.setVpoints(3)
        rs.setHpoints(4)
        rs.setExpTime(0.02)
        if cover_enabled:
            rs.setCoverScan()
        return "\n".join(rs.getSchestr()) + "\n"

    def assertDecision(self, requested, expected, model="EIGER4M"):
        enabled, actual_model, reason = self.makeConfig().decideCoverScan(
            requested)
        self.assertEqual(enabled, expected)
        self.assertEqual(actual_model, model)
        if requested and not expected:
            self.assertIsNotNone(reason)
        return enabled

    def test_csv_off_preserves_full_schedule_for_setting_off_and_on(self):
        self.writeBssConfig(["EIGER4M"])
        for value in ("false", "true"):
            self.writeBeamlineIni(value)
            enabled = self.assertDecision(False, False)
            self.assertEqual(
                self.makeSchedule(enabled), self.baseline_schedule)

    def test_csv_on_setting_on_adds_only_cover_line(self):
        self.writeBssConfig(["EIGER16M"])
        self.writeBeamlineIni("true")
        enabled = self.assertDecision(True, True, model="EIGER16M")
        schedule = self.makeSchedule(enabled)
        self.assertEqual(schedule.count(COVER_LINE), 1)
        self.assertEqual(
            schedule.replace(COVER_LINE + "\n", ""),
            self.baseline_schedule)

    def test_csv_on_setting_off_preserves_no_cover_baseline(self):
        self.writeBssConfig(["EIGER4M"])
        self.writeBeamlineIni("false")
        enabled = self.assertDecision(True, False)
        self.assertEqual(self.makeSchedule(enabled), self.baseline_schedule)

    def test_missing_or_invalid_ini_disables_cover(self):
        self.writeBssConfig(["EIGER4M"])
        enabled = self.assertDecision(True, False)
        self.assertEqual(self.makeSchedule(enabled), self.baseline_schedule)

        self.writeBeamlineIni("invalid")
        enabled = self.assertDecision(True, False)
        self.assertEqual(self.makeSchedule(enabled), self.baseline_schedule)

    def test_missing_section_or_key_disables_cover(self):
        self.writeBssConfig(["EIGER4M"])
        self.write(self.beamline_ini, "[other]\nvalue = true\n")
        enabled = self.assertDecision(True, False)
        self.assertEqual(self.makeSchedule(enabled), self.baseline_schedule)

        self.write(self.beamline_ini, "[detector]\nother = true\n")
        enabled = self.assertDecision(True, False)
        self.assertEqual(self.makeSchedule(enabled), self.baseline_schedule)

    def test_missing_or_multiple_detector_disables_cover(self):
        self.writeBssConfig([])
        self.writeBeamlineIni("true")
        enabled = self.assertDecision(True, False, model="UNKNOWN")
        self.assertEqual(self.makeSchedule(enabled), self.baseline_schedule)

        self.writeBssConfig(["EIGER16M", "EIGER4M"])
        enabled = self.assertDecision(True, False, model="UNKNOWN")
        self.assertEqual(self.makeSchedule(enabled), self.baseline_schedule)

    def test_missing_bss_config_disables_cover(self):
        self.writeBeamlineIni("true")
        enabled = self.assertDecision(True, False, model="UNKNOWN")
        self.assertEqual(self.makeSchedule(enabled), self.baseline_schedule)

    def test_commented_detector_is_ignored(self):
        self.write(
            self.bss_config,
            "#_detector_begin:\n#_Name:EIGER16M\n#_detector_end:\n"
            "_detector_begin:\n_Name:EIGER4M\n_detector_end:\n")
        self.writeBeamlineIni("true")
        enabled = self.assertDecision(True, True)
        schedule = self.makeSchedule(enabled)
        self.assertEqual(schedule.count(COVER_LINE), 1)
        self.assertEqual(
            schedule.replace(COVER_LINE + "\n", ""),
            self.baseline_schedule)


if __name__ == "__main__":
    unittest.main()

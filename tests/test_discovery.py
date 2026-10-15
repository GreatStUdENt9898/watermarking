"""
Unit tests for DatasetDiscoverer across simulated CoMoFoD and CASIA structures.
"""
from pathlib import Path
import shutil
import tempfile
import unittest

import cv2
import numpy as np

from src.data.discovery import DatasetDiscoverer


class TestDatasetDiscoverer(unittest.TestCase):

    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp())
        self.dummy_img = np.ones((50, 50, 3), dtype=np.uint8) * 100
        self.dummy_mask = np.zeros((50, 50), dtype=np.uint8)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_discover_comofod_structure(self):
        """Discovers CoMoFoD files (_O, _B, _F, _F_BC1) and maps to base binary mask."""
        comofod_dir = self.test_dir / "comofod"
        comofod_dir.mkdir()

        cv2.imwrite(str(comofod_dir / "001_O.png"), self.dummy_img)
        cv2.imwrite(str(comofod_dir / "001_B.png"), self.dummy_mask)
        cv2.imwrite(str(comofod_dir / "001_F.png"), self.dummy_img)
        cv2.imwrite(str(comofod_dir / "001_F_BC1.png"), self.dummy_img)

        discoverer = DatasetDiscoverer(self.test_dir)
        samples = discoverer.discover_comofod()

        # Should find 1 authentic ('001_O') and 2 tampered ('001_F', '001_F_BC1')
        self.assertEqual(len(samples), 3)

        auth_samples = [s for s in samples if s.class_label == "authentic"]
        tp_samples = [s for s in samples if s.class_label == "tampered"]

        self.assertEqual(len(auth_samples), 1)
        self.assertEqual(len(tp_samples), 2)
        self.assertEqual(auth_samples[0].sample_id, "comofod_001_O")

        # Both forged variations map to the same binary mask '001_B.png'
        for s in tp_samples:
            self.assertIsNotNone(s.mask_path)
            self.assertEqual(s.mask_path.name, "001_B.png")
            self.assertEqual(s.source_group_id, "comofod_001")

    def test_discover_casia_structure(self):
        """Discovers CASIA v2.0 Au/ and Tp/ directories with groundtruth lookup."""
        casia_dir = self.test_dir / "casia2"
        au_dir = casia_dir / "Au"
        tp_dir = casia_dir / "Tp"
        gt_dir = casia_dir / "CASIA 2 Groundtruth"

        au_dir.mkdir(parents=True)
        tp_dir.mkdir(parents=True)
        gt_dir.mkdir(parents=True)

        cv2.imwrite(str(au_dir / "Au_nat_00001.jpg"), self.dummy_img)
        cv2.imwrite(str(tp_dir / "Tp_S_CRN_M_N_nat00001_nat00002_00001.tif"), self.dummy_img)
        cv2.imwrite(str(gt_dir / "Tp_S_CRN_M_N_nat00001_nat00002_00001_gt.png"), self.dummy_mask)

        discoverer = DatasetDiscoverer(self.test_dir)
        samples = discoverer.discover_casia2()

        self.assertEqual(len(samples), 2)
        au_s = [s for s in samples if s.class_label == "authentic"][0]
        tp_s = [s for s in samples if s.class_label == "tampered"][0]

        self.assertEqual(au_s.dataset_source, "casia2")
        self.assertEqual(tp_s.manipulation_type, "splicing")
        self.assertIsNotNone(tp_s.mask_path)
        self.assertEqual(tp_s.mask_path.name, "Tp_S_CRN_M_N_nat00001_nat00002_00001_gt.png")


if __name__ == "__main__":
    unittest.main()

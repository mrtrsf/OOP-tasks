from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import build_diagrams

ROOT = Path(__file__).resolve().parents[1]


class DiagramGenerationTests(unittest.TestCase):
    def test_generator_writes_valid_project_svgs(self) -> None:
        build_diagrams.main()
        files = sorted((ROOT / "diagrams").glob("*.svg"))
        self.assertEqual(len(files), 12)
        for svg in files:
            with self.subTest(svg=svg.name):
                tree = ET.parse(svg)
                root = tree.getroot()
                self.assertTrue(root.tag.endswith("svg"))
                self.assertGreater(svg.stat().st_size, 1000)

    def test_diagram_index_marks_target_web_model_as_planned(self) -> None:
        index = (ROOT / "diagrams" / "index.md").read_text(encoding="utf-8")
        self.assertIn("12_target_web_architecture.svg", index)
        self.assertIn("Запроєктовано, не реалізовано", index)


if __name__ == "__main__":
    unittest.main(verbosity=2)

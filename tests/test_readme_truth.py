"""
Local deterministic documentation regression tests.
"""

import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location(
    'readme_truth',
    ROOT / 'tools/readme_truth.py'
)

mod = importlib.util.module_from_spec(spec)

spec.loader.exec_module(mod)


class ReadmeRealityTests(unittest.TestCase):

    def test_generator_matches_tracked_readme(self):

        self.assertEqual(
            mod.render(ROOT),
            (ROOT / 'README.md').read_text(
                encoding='utf-8'
            )
        )

    def test_reproduction_is_deterministic(self):

        self.assertEqual(
            mod.render(ROOT),
            mod.render(ROOT)
        )

    def test_no_network_claim_or_economic_promotion(self):

        doc = mod.render(ROOT)

        for phrase in (
            'public P2P networking',
            'mainnet readiness',
            'HISTORICAL SNAPSHOT ONLY',
            'releases/latest',
            'Gate 3',
            'AUNEYA technical whitepaper'
        ):

            self.assertIn(
                phrase,
                doc
            )


    def test_v110_research_identity_and_security_boundary(self):

        doc = mod.render(ROOT)

        self.assertIn(
            '| v1.10 | Offline independent high-water keeper research |',
            doc
        )

        self.assertIn(
            'not a published v1.10 release',
            doc
        )

        self.assertIn(
            'no independently proven remote retention',
            doc
        )

        self.assertIn(
            'independent physical-device trials',
            doc
        )

    def test_missing_source_is_rejected(self):

        bad = mod.MILESTONES + (
            (
                '2.0',
                'fictional',
                'missing.py',
                'missing.md',
                'missing.py'
            ),
        )

        with patch.object(
            mod,
            'MILESTONES',
            bad
        ):

            with self.assertRaisesRegex(
                ValueError,
                'Missing evidence'
            ):

                mod.render(ROOT)

    def test_published_source_cannot_exceed_local_version(self):

        with patch.object(
            mod,
            'manifest_version',
            return_value='0.0.1'
        ):

            with self.assertRaisesRegex(
                ValueError,
                'newer than local source'
            ):

                mod.evidence(ROOT)


class IndependenceTests(unittest.TestCase):
    def test_governance_consistency(self):
        files = [
            'README.md',
            'docs/PROJECT-INDEPENDENCE.md',
            'docs/auneya/AUNEYA-PROTOCOL-CHARTER.md',
            'docs/auneya/AUNEYA-WHITEPAPER-V0.1-DRAFT.md',
            'docs/auneya/AUNEYA-ROADMAP-V1.9.md'
        ]

        for f in files:
            data = (ROOT / f).read_text(
                encoding='utf-8'
            ).lower()

            for term in (
                'nightfall-wizard',
                'nightfallcoin.org',
                'independen'
            ):
                self.assertIn(term, data, f)




class AcceleratedEvolutionTests(unittest.TestCase):

    def test_strategic_roadmap_is_prominent(self):

        document = mod.render(ROOT)

        heading = (
            '## Strategic roadmap: '
            'Vision 2226 - Engineering Now'
        )

        self.assertEqual(
            document.count(heading),
            1,
        )

        self.assertLess(
            document.index(heading),
            document.index('## Release truth'),
        )

        self.assertIn(
            '\n'.join(
                mod.evolution_summary(ROOT)
            ),
            document,
        )

    def test_research_version_not_advanced(self):

        document = mod.render(ROOT)

        self.assertIn(
            'AUNEYA research implementation | **v'
            + mod.MILESTONES[-1][0]
            + '**',
            document,
        )

        self.assertIn(
            'Roadmap targets are not implementation evidence.',
            document,
        )

    def test_scenario_not_development_deadline(self):

        document = (
            ROOT / mod.EVOLUTION_ROADMAP
        ).read_text(encoding='utf-8')

        self.assertIn(
            '2226 is a strategic analysis horizon, '
            'not a development deadline.',
            document,
        )

        self.assertIn(
            'No milestone is assigned to these calendar periods.',
            document,
        )

        self.assertIn(
            'No artificial waiting periods.',
            document,
        )

    def test_missing_roadmap_rejected(self):

        import tempfile

        with tempfile.TemporaryDirectory() as directory:

            with self.assertRaisesRegex(
                ValueError,
                'Missing evidence',
            ):

                mod.evolution_summary(
                    Path(directory)
                )

    def test_damaged_roadmap_rejected(self):

        import tempfile

        original = (
            ROOT / mod.EVOLUTION_ROADMAP
        ).read_text(encoding='utf-8')

        cases = (
            (
                original.replace(
                    '<!-- EVOLUTION-README:END -->',
                    '',
                ),
                'markers',
            ),
            (
                original.replace(
                    '2226 is a strategic analysis horizon, '
                    'not a development deadline.',
                    '2226 is a development deadline.',
                ),
                'boundary',
            ),
            (
                '\n'.join(
                    line
                    for line in original.splitlines()
                    if not line.startswith('| v2.35 |')
                ),
                'milestone sequence',
            ),
            (
                '\n'.join(
                    line
                    for line in original.splitlines()
                    if not line.startswith('| v10.0 |')
                ),
                'architecture sequence',
            ),
            (
                original.replace(
                    '| Gate 12 | Independent autonomy validation | OPEN |',
                    '| Gate 12 | Independent autonomy validation | COMPLETE |',
                ),
                'gate sequence',
            ),
        )

        with tempfile.TemporaryDirectory() as directory:

            root = Path(directory)

            target = root / mod.EVOLUTION_ROADMAP

            target.parent.mkdir(
                parents=True
            )

            for damaged, message in cases:

                with self.subTest(message=message):

                    self.assertNotEqual(
                        damaged,
                        original,
                    )

                    target.write_text(
                        damaged,
                        encoding='utf-8',
                    )

                    with self.assertRaisesRegex(
                        ValueError,
                        message,
                    ):

                        mod.evolution_summary(root)

    def test_canonical_project_links(self):

        for filename in (
            'AUNEYA-PROTOCOL-CHARTER.md',
            'AUNEYA-WHITEPAPER-V0.1-DRAFT.md',
            'AUNEYA-ROADMAP-V1.9.md',
            'AUNEYA-GATE3-DEVICE-ACCEPTANCE.md',
        ):

            content = (
                ROOT / 'docs/auneya' / filename
            ).read_text(encoding='utf-8')

            self.assertIn(
                '(AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md)',
                content,
                filename,
            )


class AuneyaVisualIdentityTests(unittest.TestCase):
    def test_brand_and_navigation(self):
        doc = mod.render(ROOT)
        self.assertTrue(doc.startswith('# AUNEYA — Powered by WVP\n'))
        self.assertIn('](docs/assets/auneya-readme-hero.svg)', doc)
        self.assertIn('### Explore · Build · Research · Verify', doc)
        self.assertIn('Production remains subject to documented gates.', doc)
        self.assertNotIn('img.shields.io/github/v/release/', doc)

    def test_visual_identity_reflects_canonical_paradigm_objective(self):
        import xml.etree.ElementTree as ET

        doc = mod.render(ROOT)
        svg = ET.parse(ROOT / 'docs/assets/auneya-readme-hero.svg')
        visible = ' '.join(
            node.text or ''
            for node in svg.getroot().iter('{http://www.w3.org/2000/svg}text')
        )
        for phrase in (
            'ARCHITECTING', 'AUTONOMOUS REALITY',
            'STRATEGIC OBJECTIVE: PARADIGM ARCHITECT',
            'VISION 2226', 'CONSCIOUS EVOLUTION', 'ENGINEERING NOW',
            'POWERED BY WVP', 'EVOLUTION',
            'Witness architecture research', 'Technical verification core',
        ):
            self.assertIn(phrase, visible)
        self.assertIn(
            'strategic objective: Paradigm Architect; Vision 2226', doc
        )
        self.assertIn(
            '**Strategic objective:** [Paradigm Architect of Autonomous Reality]'
            '(#paradigm-architect-of-autonomous-reality)', doc
        )
        self.assertIn('**Research only:**', doc)

    def test_svg_is_local_and_static(self):
        import xml.etree.ElementTree as ET
        path = ROOT / 'docs/assets/auneya-readme-hero.svg'
        root = ET.parse(path).getroot()
        self.assertEqual(root.tag, '{http://www.w3.org/2000/svg}svg')
        for element in root.iter():
            name = element.tag.rsplit('}', 1)[-1]
            self.assertNotIn(name, ('script', 'foreignObject', 'image', 'a', 'use'))
            for key, value in element.attrib.items():
                self.assertFalse(key.lower().startswith('on'))
                if 'url(' in value:
                    self.assertTrue(value.startswith('url(#'))


class ParadigmRoadmapTests(unittest.TestCase):

    def test_complete_paradigm_roadmap_is_embedded(self):
        source = (ROOT / mod.PARADIGM_ROADMAP).read_text(
            encoding='utf-8'
        ).rstrip().splitlines()
        document = mod.render(ROOT)
        heading = '## Paradigm Architect of Autonomous Reality'
        start = document.index(heading + '\n')
        end = document.index('## Project independence and governance', start)
        section = document[start:end]
        self.assertEqual(document.count(heading + '\n'), 1)
        self.assertLess(start, document.index('## Release truth'))
        expected = '\n'.join(
            ('#' + line if line.startswith(('## ', '### ')) else line).rstrip()
            for line in source[2:]
        )
        self.assertTrue(section.endswith(expected + '\n\n'))
        self.assertIn('[canonical Paradigm Architect Roadmap]('
                      + mod.PARADIGM_ROADMAP + ')', section)

    def test_missing_paradigm_roadmap_is_rejected(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'Missing evidence'):
                mod.paradigm_roadmap(Path(directory))


if __name__ == '__main__':
    unittest.main()

"""python3 -I tools/check_test.py (no network)."""
import importlib.util
import json
import pathlib
import unittest

SPEC = importlib.util.spec_from_file_location(
    'check', pathlib.Path(__file__).with_name('check.py'))
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)

PACKAGE = 'com.example.app'
LINK = 'samsungapps://ProductDetail/' + PACKAGE
LIVE = {PACKAGE: {'version_code': 5, 'version_name': '1.4'}}


def run(minimum, live=LIVE, store=lambda _: '1.4', **changes):
    data = {'min_version_code': minimum, 'store_url': LINK, 'store': LINK, **changes}
    return CHECK.check(PACKAGE, json.dumps(data).encode(), live, store)


def unreachable(_):
    raise OSError('offline')


class CheckTest(unittest.TestCase):
    def test_at_or_below_the_live_version(self):
        for minimum in (0, 1, 2, 5):
            self.assertEqual(run(minimum), [])

    def test_above_the_live_version(self):
        for minimum in (6, 999):
            self.assertTrue(run(minimum))

    def test_no_record_or_wrong_record(self):
        self.assertTrue(run(2, live={}))
        self.assertTrue(run(2, live={PACKAGE: {'version_code': '5', 'version_name': '1.4'}}))
        self.assertEqual(run(1, live={}), [])

    def test_the_store_must_show_the_recorded_version(self):
        self.assertTrue(run(5, store=lambda _: '1.3'))   # not live yet
        self.assertTrue(run(5, store=lambda _: None))    # no listing
        self.assertTrue(run(5, store=unreachable))
        self.assertEqual(run(1, store=unreachable), [])

    def test_wrong_numbers(self):
        for minimum in (-1, 1.5, '2', True, None):
            self.assertTrue(run(minimum))

    def test_wrong_link_and_broken_file(self):
        self.assertTrue(run(0, store_url='https://example.com'))
        for raw in (b'{', b'[]', b'\xff\xfe', b' ' * 5000):
            self.assertTrue(CHECK.check(PACKAGE, raw, LIVE, None))


if __name__ == '__main__':
    unittest.main()

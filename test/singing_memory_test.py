import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('singing_memory', Path(__file__).parents[1] / 'scripts/singing_memory.py')
memory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(memory)


class MemoryAdmissionTest(unittest.TestCase):
    def test_free_ram_does_not_hide_commit_exhaustion(self):
        self.assertIn('commit', memory.admission_reason({'available_physical_mib': 5000, 'available_commit_mib': 92}))

    def test_unknown_is_not_admitted(self):
        self.assertIsNotNone(memory.admission_reason({}))

    def test_loaded_model_has_separate_remaining_budget(self):
        sample = {'available_physical_mib': 5000, 'available_commit_mib': 12000}
        self.assertIsNotNone(memory.admission_reason(sample))
        self.assertIsNone(memory.admission_reason(sample, loaded=True))

    def test_physical_ram_still_required(self):
        self.assertIsNotNone(memory.admission_reason({'available_physical_mib': 2000, 'available_commit_mib': 32000}))

    def test_loaded_model_does_not_pay_startup_allowance_twice(self):
        sample = {'available_physical_mib': 2500, 'available_commit_mib': 12000}
        self.assertIsNone(memory.admission_reason(sample, loaded=True))
        self.assertIsNotNone(memory.admission_reason(sample))
        sample['available_physical_mib'] = 1900
        self.assertIsNotNone(memory.admission_reason(sample, loaded=True))



class ReleaseImageModelsTest(unittest.TestCase):
    """ComfyUI is asked to unload before a song; it must never cost the song."""

    def setUp(self):
        import os
        import urllib.request
        self.os, self.request = os, urllib.request
        self.saved = {k: os.environ.get(k) for k in ('ALPHA_SINGING_FREE_GPU', 'ALPHA_COMFYUI_URL')}
        self.real_urlopen = urllib.request.urlopen

    def tearDown(self):
        self.request.urlopen = self.real_urlopen
        for key, value in self.saved.items():
            if value is None:
                self.os.environ.pop(key, None)
            else:
                self.os.environ[key] = value

    def test_posts_unload_to_comfyui_free(self):
        seen = {}

        class Answer:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *exc): return False

        def fake(request, timeout):
            seen.update(url=request.full_url, method=request.get_method(), body=request.data, timeout=timeout)
            return Answer()

        self.os.environ['ALPHA_COMFYUI_URL'] = 'http://127.0.0.1:8188/'
        self.os.environ.pop('ALPHA_SINGING_FREE_GPU', None)
        self.request.urlopen = fake
        self.assertTrue(memory.release_image_models(timeout=2))
        self.assertEqual(seen['url'], 'http://127.0.0.1:8188/free')
        self.assertEqual(seen['method'], 'POST')
        self.assertEqual(seen['timeout'], 2)
        import json
        self.assertEqual(json.loads(seen['body']), {'unload_models': True, 'free_memory': True})

    def test_a_down_or_slow_comfyui_is_not_an_error(self):
        def fail(request, timeout):
            raise TimeoutError('timed out')
        self.os.environ.pop('ALPHA_SINGING_FREE_GPU', None)
        self.request.urlopen = fail
        self.assertFalse(memory.release_image_models(timeout=0.1))

    def test_it_can_be_turned_off(self):
        def must_not_run(request, timeout):
            raise AssertionError('ComfyUI was called with ALPHA_SINGING_FREE_GPU=0')
        self.os.environ['ALPHA_SINGING_FREE_GPU'] = '0'
        self.request.urlopen = must_not_run
        self.assertFalse(memory.release_image_models())


if __name__ == '__main__':
    unittest.main()

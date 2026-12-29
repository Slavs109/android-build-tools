import importlib.util, pathlib, unittest
P = pathlib.Path(__file__).resolve().parents[1] / 'scripts/glb_winding_audit.py'
S = importlib.util.spec_from_file_location('glb_winding_audit', P); M = importlib.util.module_from_spec(S); S.loader.exec_module(M)
POS = [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]
OUT = [0, 2, 1, 0, 1, 3, 1, 2, 3, 0, 3, 2]
class WindingTests(unittest.TestCase):
    def test_outward_tetrahedron_passes(self): self.assertEqual(M.inverted_components(POS, OUT), 0)
    def test_inverted_tetrahedron_is_reported(self): self.assertEqual(M.inverted_components(POS, OUT[::-1]), 1)
    def test_open_surface_is_not_judged(self): self.assertEqual(M.inverted_components(POS, OUT[::-1][:9]), 0)
if __name__ == '__main__': unittest.main()

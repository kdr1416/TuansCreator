import unittest

from tools.master_edit import next_volume, sfx_graph


class SfxGraphTest(unittest.TestCase):
    def test_cues_follow_the_engine(self) -> None:
        props = {"fps": 30, "durationInFrames": 90, "sfx": [
            {"id": "S1", "src": "media/a.wav", "startFrame": 15, "volume": 0.7},
            {"id": "S2", "src": "media/b.wav", "startFrame": 60, "startFrom": 3, "durationFrames": 9},
        ]}
        srcs, graph, dur = sfx_graph(props)
        self.assertEqual(srcs, ["media/a.wav", "media/b.wav"])
        self.assertEqual(dur, 3.0)
        self.assertIn("volume=0.7,adelay=500:all=1[s1]", graph)
        self.assertIn("atrim=start=0.1000:duration=0.3000", graph)
        self.assertIn("adelay=2000:all=1[s2]", graph)
        self.assertIn("amix=inputs=3:normalize=0", graph)

    def test_no_cues_is_silence(self) -> None:
        srcs, graph, _ = sfx_graph({"fps": 30, "durationInFrames": 30, "sfx": []})
        self.assertEqual(srcs, [])
        self.assertTrue(graph.startswith("[0:a]amix=inputs=1"))


class VolumeSearchTest(unittest.TestCase):
    def test_first_step_assumes_unit_slope(self) -> None:
        self.assertEqual(next_volume([(4.0, -14.0)], -12.0), 6.0)

    def test_secant_uses_the_flattened_slope(self) -> None:
        # +3 dB of gain only gave +1.5 LU, so 1 LU more needs 2 dB
        self.assertEqual(next_volume([(4.0, -14.5), (7.0, -13.0)], -12.0), 9.0)

    def test_slope_is_clamped(self) -> None:
        self.assertEqual(next_volume([(4.0, -13.0), (8.0, -13.0)], -12.0), 13.0)


if __name__ == "__main__":
    unittest.main()


def test_clean_graph_keeps_ai_voice_before_start():
    from tools.master_edit import DE_ROOM, clean_graph
    assert clean_graph(0) == f"[0:a]{DE_ROOM}[o]"
    g = clean_graph(15.48)
    assert "atrim=end=15.48" in g and "atrim=start=15.48" in g and g.count(DE_ROOM) == 1 and g.endswith("[o]")

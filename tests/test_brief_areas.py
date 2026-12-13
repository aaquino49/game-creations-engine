"""brief_areas: which files a task brief claims (drives lane parallelism)."""
import ast
import re
import unittest
from pathlib import Path

ORCH = Path(__file__).resolve().parent.parent / "template" / "orchestrator" / "orchestrator.py"
NEEDED = {"BRIEF_PATH_RE", "SHARED_DIRS", "READ_ONLY_REFS", "BRIEF_DIR_RE", "BRIEF_BARE_RE", "brief_areas",
          "areas_overlap", "READ_ONLY_CLAUSE_RE", "CLAUSE_SPLIT_RE", "read_only_mentions"}


def load_brief_areas():
    """Pull just brief_areas and its constants out of the orchestrator (importing it needs a project config)."""
    tree = ast.parse(ORCH.read_text(encoding="utf-8"))
    keep = []
    for node in tree.body:
        names = {t.id for t in getattr(node, "targets", []) if isinstance(t, ast.Name)}
        if (isinstance(node, ast.FunctionDef) and node.name in NEEDED) or names & NEEDED:
            keep.append(node)
    ns = {"re": re}
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(ORCH), "exec"), ns)
    return ns


_ns = load_brief_areas()
brief_areas, areas_overlap = _ns["brief_areas"], _ns["areas_overlap"]


class BriefAreasTest(unittest.TestCase):
    def test_full_paths_and_shared_dirs(self):
        text = "Modify `game/scripts/ui/hud.gd` and add `game/tests/test_hud.gd`."
        self.assertEqual(brief_areas(text), {"game/scripts/ui/hud.gd"})

    def test_tests_only_brief_claims_its_test_files(self):
        text = "- `game/tests/test_roster_layout.gd` (4 failing)\n- `game/tests/test_roster_panel.gd` (2)"
        self.assertEqual(brief_areas(text), {"game/tests/test_roster_layout.gd", "game/tests/test_roster_panel.gd"})

    def test_two_tests_only_briefs_do_not_overlap(self):
        a = brief_areas("`game/tests/test_a.gd`")
        b = brief_areas("`game/tests/test_b.gd`")
        self.assertTrue(a and b and not (a & b))

    def test_folder_plus_bare_names_on_one_line(self):
        text = "- **Files:** create `game/assets/icons/` PNGs: `icon_hub.png`, `icon_squad.png`. Add rows to x."
        self.assertEqual(brief_areas(text), {"game/assets/icons/", "game/assets/icons/icon_hub.png",
                                             "game/assets/icons/icon_squad.png"})

    def test_bare_names_follow_the_nearest_earlier_path(self):
        text = ("`game/assets/icons/icon_a.png`, `icon_b.png`, and `game/assets/ui/banner_a.png`, `banner_b.png`")
        self.assertEqual(brief_areas(text), {"game/assets/icons/icon_a.png", "game/assets/icons/icon_b.png",
                                             "game/assets/ui/banner_a.png", "game/assets/ui/banner_b.png"})

    def test_bare_names_ignored_without_an_earlier_path_on_the_line(self):
        text = "Use `x.png` from `game/a/b/`.\nAlso `y.gd` alone."
        self.assertEqual(brief_areas(text), {"game/a/b/"})

    def test_folder_area_overlaps_files_inside_it(self):
        self.assertTrue(areas_overlap({"game/assets/icons/"}, {"game/assets/icons/icon_hub.png"}))
        self.assertFalse(areas_overlap({"game/assets/icons/"}, {"game/assets/ui/banner.png"}))

    def test_glob_is_not_a_folder_area(self):
        # Zombie Siege T-260: "grep game/scripts/sim/*job*.gd" made the whole sim/ folder an area and idled a lane.
        self.assertEqual(brief_areas("Find it: `grep -rln x game/scripts/sim/*job*.gd`."), set())

    def test_context_folders_are_not_areas(self):
        self.assertEqual(brief_areas("Look around `game/scripts/` first."), set())

    def test_read_only_reference_is_not_claimed(self):
        text = "Match `game/src/assets/style_reference.png`; create `game/src/assets/hero.png`."
        self.assertEqual(brief_areas(text), {"game/src/assets/hero.png"})

    def test_read_only_clause_is_not_claimed(self):
        # Zombie Siege T-344/T-345: each brief named the other's file as read-only, and they serialized for nothing.
        text = ("Fix `game/scripts/ui/colony_hub.gd`. `game/data/victory.json` is read-only.\n"
                "Tests in `game/tests/test_hub.gd` (`game/scripts/sim/exodus_path.gd`: do not edit).")
        self.assertEqual(brief_areas(text), {"game/scripts/ui/colony_hub.gd"})

    def test_path_also_named_writably_still_counts(self):
        text = "Edit `game/data/victory.json`. Elsewhere, `game/data/victory.json` stays unchanged for Cure."
        self.assertEqual(brief_areas(text), {"game/data/victory.json"})


if __name__ == "__main__":
    unittest.main()

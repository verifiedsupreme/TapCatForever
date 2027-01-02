# The layout tests again with the Forged look on (db.ui.skin = "forged" when the window is first built): the Casino's
# layouts and Party Games, the profession view labels, Solitaire, chess, the Adventure page, the title picker and
# title line, the Faire's view, the news popup, the mine's screen, the gear list, the cat's clip and pins, the
# Adventure banner, the welcome back card and the Shop. Each must pass as it does in
# classic, every window they build must really be Forged, and no skin hook may fail (TCF.skinErrors).
#
# (Left out on purpose: the tests of the classic header and window sizes, test_wincompact, test_winpane,
# test_winsize and test_compendium_place, which check classic's exact header rows and the 920 px window: Forged puts
# the tabs in a sidebar and the window is wider by it; test_faire_sides, which checks the classic night palette's
# exact colours, which Forged changes; test_adv_fit and test_update_line, which build no window.)
import os, importlib.util

TWINS = ["test_casino_layout", "test_casino_party", "test_prof_view_labels", "test_solitaire_ui", "test_chess_ui",
         "test_adv_layout", "test_title_ui", "test_title_picker", "test_faire_view",
         "test_news_popup", "test_mine_screen", "test_gear_list", "test_cat_clip", "test_preview_pins",
         "test_adv_banner", "test_welcome_back", "test_shop"]

FORCE = r'''
local T = TapCatForever
_forgedWindows = 0
local orig = T.ActivateSkin
function T:ActivateSkin()
  if self.db and self.db.ui then self.db.ui.skin = "forged" end
  local s = orig(self)
  if s and s.key == "forged" then _forgedWindows = _forgedWindows + 1 end
  return s
end
'''

def check(seed, load_addon):
    here = os.path.dirname(os.path.abspath(__file__))
    runtimes = []
    def load_forged(login=True):
        lua = load_addon(login=False)
        lua.execute(FORCE)
        if login: lua.execute('_fire("ADDON_LOADED", "TapCatForever"); _fire("PLAYER_LOGIN")')
        runtimes.append(lua)
        return lua
    done = []
    for name in TWINS:
        path = os.path.join(here, name + ".py")
        if not os.path.exists(path): continue
        spec = importlib.util.spec_from_file_location(name + "_forged", path)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        del runtimes[:]
        try:
            mod.check(seed, load_forged)
        except Exception as e:
            raise AssertionError("%s in the Forged look: %s" % (name, e))
        built = sum(int(lua.eval("_forgedWindows") or 0) for lua in runtimes)
        assert built > 0, "%s in the Forged look: no window was built in Forged" % name
        errs = []
        for lua in runtimes:
            n = int(lua.eval("#TapCatForever.skinErrors") or 0)
            for i in range(1, n + 1): errs.append(lua.eval("TapCatForever.skinErrors[%d]" % i))
        assert not errs, "%s in the Forged look: skin errors:\n  %s" % (name, "\n  ".join(sorted(set(errs))[:10]))
        done.append(name[5:])
    print("layout tests in the Forged look (%d: %s): all checks passed" % (len(done), ", ".join(done)))

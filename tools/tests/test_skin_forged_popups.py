# The popup tests again with the Forged look on (db.ui.skin = "forged" when the window is first built): the
# Treasure Bag, the Cat family card, the Compendium, the Faire's reveal and Silas's pouches, the quiet hand tips,
# Discord, the Hall of Renown, the dye vats, the companions and their treats, the loot box, the death roll's invite and
# the party expeditions' prompt. Each must pass as it does in classic, and no restyle may fail (TCF.skinErrors, and
# the popups' own list). (The news popup, the welcome back card, the Faire's view, the title picker and chess run in
# test_skin_forged_layouts.py.)
import os, importlib.util

TWINS = ["test_bag", "test_referrals", "test_compendium_all", "test_faire_reveal", "test_faire_pouches",
         "test_quiet_hand_tips", "test_discord", "test_hallofrenown", "test_dyevats", "test_companions",
         "test_companiontreats", "test_loot_care", "test_deathroll", "test_party_expeditions"]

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
    done, skinned = [], 0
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
        errs = []
        for lua in runtimes:
            n = int(lua.eval("#TapCatForever.skinErrors") or 0)
            for i in range(1, n + 1): errs.append(lua.eval("TapCatForever.skinErrors[%d]" % i))
            m = int(lua.eval("#(TapCatForever.SKINS.forged.popups.errors)") or 0)
            for i in range(1, m + 1): errs.append("popups: " + str(lua.eval("TapCatForever.SKINS.forged.popups.errors[%d]" % i)))
            skinned += int(lua.eval("(function() local n = 0; for k, v in pairs(_G) do if type(k) == 'string' and k:find('^TapCatForever') and type(v) == 'table' and rawget(v, 'fgPopup') then n = n + 1 end end; return n end)()") or 0)
        assert not errs, "%s in the Forged look: skin errors:\n  %s" % (name, "\n  ".join(sorted(set(errs))[:10]))
        done.append(name[5:])
    assert skinned > 0, "no popup was restyled in the Forged look"
    print("popup tests in the Forged look (%d: %s; %d popups restyled): all checks passed" % (len(done), ", ".join(done), skinned))

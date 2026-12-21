# 1.9.2 hotfix

## Fixes
- Professions: the creatures in the Hunting Grounds and Cloth Spots now fit inside their boxes, with nothing cut off at the edges.
- Professions: the Skinning button that opens the Hunting Grounds now says Beasts, so it fits inside its button.
- Darkmoon Faire: a companion prize on the big card stays whole inside its window as it turns.

## For the developer
- Model fit (fix/model-fit): UI_ModelFit.lua is one shared fitter, TCF.ModelFit.NewBox. The Adventure page's measuring parts moved there unchanged (the Adventure page keeps its own display-scale setting, so enemies look the same). The Hunting Grounds and Cloth Spots rows and the Faire's big card use it: a clipping frame the size of the box less its 3 px border, a ModelScene in it, the creature fitted with a 2 px margin, feet on the floor, at every turn it makes (the Faire card's 0.5 +- 0.6 radians). A creature with no model shows its material like before. ModelBoundsData.lua has size rows for all 17 profession creatures now.
- Please check once in game: `/run TapCatForever:ModelFitDebug()` prints how each box's creature was fitted. Boxes assume the game draws a 3D scene's creature without its display scale (what the 1.7.11 companion previews and the Earthborer suggested). If big creatures look small or small ones too big, try `/run TapCatForever:ModelFitDisplayScale(true)` and tell me which way looks right.

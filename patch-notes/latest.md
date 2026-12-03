# TapCatForever 1.7.13
Renown fixes: boosted clicks no longer count Renown twice, the Professions page can't get stuck, and changing your computer's clock no longer pays out.

**Professions page fixes**
- A cat whose business numbers had gone wrong (for example after reaching a huge Renown) could get its Professions page stuck showing another cat, with none of the buttons working. Broken numbers are now repaired when the game loads them, big numbers are written safely, and if the page ever hits a problem it keeps working and tells you in chat what went wrong.

**Renown fixes**
- Clicks by hand boosted by Sharp Tools, a glint or a rich spot counted Renown twice, so a cat's income could snowball to millions of Renown in about a week. Renown now counts once on every click.
- Moving your computer's clock back and forward again no longer gives your other cats another day of offline work. Professions now count time by the realm's clock.
- Hiding from a patrol speeds up only the cat that hid, not every cat with the same profession.
- A one-time correction: any cat above 25,000 Renown, which only this bug could reach, is brought down to 25,000, with its Trade Gold to match. Everyone else is untouched, and Renown grows normally past 25,000 from here on. You'll see a chat line if one of your cats was corrected.

# Kit cards for the small parts

Turns the existing CubbyCAD parts into cards you press out, and stacks them for the Snapmaker U1. Colors, counts and plates are all in `cards.yml`.

Print `kit-cards/plates/fit-test-centauri.3mf` first. It's for the Centauri Carbon in any PLA, 11 g and 24 minutes. `fit-test-centauri-sails.3mf` is the sails in PETG, 7 g and 18 minutes. `fit-test.3mf` is the stacked version for the U1. The files in `kit-cards/plates` have the printer, filaments and 0.28 mm settings in them already. On the U1 the heads are brown, gold and black PLA, then white PETG. Leave the stacks where they are, the strip on the right is for the wipe tower.

## Changing something

1. Edit `cards.yml`. `colors` picks a filament for each part, `counts` says what's on each card, and `rules` switches between the v0.9 and v0.8 counts.
2. `python3 cubby.py get part-coins part-mast part-cargo part-barrel part-cannon-v2 part-movement-wheel part-sails` (needs a signed-in cubbycad.com tab in a browser on port 9222)
3. `python3 make_cards.py` builds the cards, then `python3 cubby.py put card-masts-coins ...` uploads them and makes them private. Don't have the card open in the editor when you do, or it saves over yours.
4. Export each card from CubbyCAD as 3MF into `build/kitcards/v0.9/`.
5. `python3 stack.py queens-fleet-5`, then `./slice.sh --open build/kitcards/plates/queens-fleet-5.3mf` for a file you can open, or `./slice.sh` without `--open` to slice it.

You can also change the number of masts, coins or sails right in CubbyCAD with the card's parameters.

## Checks

- `measure.py` - grams, hours, waste and tool changes from a sliced plate
- `layers.py` - anything printed over air
- `layers.py --joined` - every card is held together in one piece
- `fit.py` - masts and coins against the loose parts and every hull

`make_cards.py` and `fit.py` read the coin, sail and cannon STLs and the hulls, so the paid sets have to be in the main checkout for `fit.py`.

"""Weather presets: every setting a look needs (sun, sky, haze, sea state,
rain, lightning, and the colours that change with them), as plain data.

A scene picks one with weather(name, fog=...) and passes the dict on as
Film.weather; the modules read the keys they need. A scene can override
any key (dict(weather("sunny"), sun=...)). The sun directions here assume
the usual set-up of this game's films: the ships sail toward +X, the land
they make for is ahead (+X, -Y), open water astern.

Keys:
  sun          vector from the scene toward the sun (need not be unit)
  sun_energy, sun_angle (deg, disc size: larger is softer), sun_color
  sky          "clear" (physical sky with cumulus), "storm" (cloud deck) or
               "night" (moonlit; sky_horizon, sky_zenith colours, stars)
  sky_strength brightness of the sky dome
  clouds       (lo, hi) noise thresholds for cumulus cover: lower lo, more cloud
  cloud_lit, cloud_shade   sunlit tops and self-shadowed middles (linear RGB, >1 glows)
  rainbow      strength of the rainbow on the rain curtain opposite the sun (0 = none)
  fog          haze colour; mist its strength at the far distance; mist_start,
               mist_depth where it begins and reaches full (m)
  exposure     film exposure (stops)
  wind, wave_scale, chop, foam    the sea state (Ocean modifier)
  rain         drop count (0 = no rain), rain_alpha, rain_glow; rain_rings
               the drop rings on the sea (defaults to 1 with rain, 0 without)
  lightning    flashes at the scene's lightning frames
  sea_deep, sea_crest, island, headland, smoke   colours
  wet          water film (clear coat) on the pieces
  lanterns     ship lantern strength (0 = none built, 1 = full night glow)
"""

PRESETS = {
    # The first hero render's afternoon look, kept exactly so new frames
    # splice with the ones already rendered: sun low behind the camera,
    # fair-weather cumulus, the last of a shower with a rainbow in it.
    "classic": dict(
        sun=(-0.90, 0.33, 0.43), sun_energy=4.2, sun_angle=0.6, sun_color=(1.0, 0.93, 0.82),
        sky="clear", sky_strength=0.32, clouds=(0.54, 0.66),
        cloud_lit=(3.2, 3.1, 2.95), cloud_shade=(1.25, 1.3, 1.4), rainbow=4.0,
        fog=(0.46, 0.56, 0.68, 1), mist=0.22, mist_start=250, mist_depth=9000,
        exposure=-0.5, wind=9.0, wave_scale=1.0, chop=1.1, foam=0.05,
        rain=22000, rain_alpha=0.2, rain_glow=0.35, lightning=False,
        sea_deep=(0.004, 0.028, 0.03, 1), sea_crest=(0.02, 0.16, 0.13, 1),
        island=(0.07, 0.16, 0.045, 1), headland=(0.05, 0.085, 0.045, 1),
        smoke=(0.85, 0.84, 0.8, 1), wet=0.0),
    # The storm, first version (kept like "classic" for its renders).
    "storm-classic": dict(
        sun=(-0.55, -0.55, 0.62), sun_energy=2.6, sun_angle=12, sun_color=(0.9, 0.93, 1.0),
        sky="storm", sky_strength=1.0,
        fog=(0.10, 0.115, 0.125, 1), mist=0.75, mist_start=80, mist_depth=5000,
        exposure=0.45, wind=15.0, wave_scale=2.2, chop=1.5, foam=0.4,
        rain=45000, rain_alpha=0.3, rain_glow=0.12, lightning=True,
        sea_deep=(0.004, 0.02, 0.02, 1), sea_crest=(0.025, 0.12, 0.09, 1),
        island=(0.06, 0.12, 0.05, 1), headland=(0.035, 0.05, 0.04, 1),
        smoke=(0.62, 0.62, 0.6, 1), wet=0.12),
}

# Clear afternoon: no rain, so no rainbow; a few small fair-weather clouds
# and almost no haze.
PRESETS["sunny"] = dict(
    PRESETS["classic"], clouds=(0.6, 0.7), rainbow=0.0, rain=0,
    mist=0.12, sun_energy=4.4)

# Showers: the afternoon with broken cloud rolling through, so the rain
# makes sense. More and bigger cumulus with grey bellies, a softer, slightly
# dimmer sun, a little more haze. Keeps the rain and the rainbow.
PRESETS["showers"] = dict(
    PRESETS["classic"], clouds=(0.44, 0.6), cloud_shade=(0.8, 0.84, 0.92),
    sun_energy=3.6, sun_angle=2.5, sun_color=(1.0, 0.94, 0.86), sky_strength=0.3,
    mist=0.3, rain=30000, rain_alpha=0.24, wind=10.5, wave_scale=1.2, foam=0.08, wet=0.04)

# A full gale: darker overcast, heavier rain driven harder, a bigger sea
# with more white water, lightning. The key still comes through a break
# behind the camera, a bit stronger than the classic storm's, so the ships
# read against the murk.
PRESETS["storm"] = dict(
    PRESETS["storm-classic"], sky_strength=0.7, sun_energy=3.0, sun_angle=8,
    fog=(0.08, 0.09, 0.1, 1), mist=0.85, mist_start=60, mist_depth=4000,
    exposure=0.55, wind=18.0, wave_scale=2.8, chop=1.7, foam=0.55,
    rain=70000, rain_alpha=0.34, rain_glow=0.1, wet=0.18,
    sea_deep=(0.003, 0.016, 0.017, 1), sea_crest=(0.02, 0.1, 0.08, 1))

# Low sun, golden light, long shadows. Sunrise comes up ahead of the ships,
# over the land they are making for, so it backlights the Queen's Fleet
# from the Corsair's deck and rims the sails; sunset is low astern and to
# the side, so it lights the ships' faces warm from behind the cameras.
_golden = dict(
    PRESETS["classic"], sun_angle=1.2, rain=0, rainbow=0.0, clouds=(0.56, 0.68), lanterns=0.2,
    sky_strength=0.45, wind=7.0, wave_scale=0.9, foam=0.03, mist=0.3, mist_start=200)
PRESETS["sunrise"] = dict(
    _golden, sun=(0.9, -0.35, 0.1), sun_energy=3.6, sun_color=(1.0, 0.66, 0.38),
    cloud_lit=(3.0, 2.2, 1.5), cloud_shade=(1.1, 0.85, 0.8),
    fog=(0.78, 0.6, 0.48, 1), exposure=-0.2)
PRESETS["sunset"] = dict(
    _golden, sun=(-0.85, 0.5, 0.09), sun_energy=3.8, sun_color=(1.0, 0.58, 0.3),
    cloud_lit=(3.2, 2.1, 1.3), cloud_shade=(1.05, 0.75, 0.75),
    fog=(0.74, 0.52, 0.42, 1), exposure=-0.25)


# Moonlit night, clear and still: the sun lamp is a cold, soft moon high
# astern (behind the cameras, so it silvers the sails and lays a path on
# the water beyond), a deep blue sky with stars, blue-black haze, and the
# ships' own lanterns doing the rest.
PRESETS["night"] = dict(
    PRESETS["classic"], sky="night", sun=(-0.6, 0.45, 0.55), sun_energy=0.09, sun_angle=0.6,
    sun_color=(0.62, 0.72, 1.0), sky_strength=1.0,
    sky_horizon=(0.012, 0.02, 0.045), sky_zenith=(0.001, 0.002, 0.006), stars=2.5,
    rain=0, rainbow=0.0, fog=(0.015, 0.022, 0.04, 1), mist=0.45, mist_start=120, mist_depth=4000,
    exposure=1.6, wind=7.0, wave_scale=0.9, foam=0.03,
    smoke=(0.5, 0.52, 0.56, 1), lanterns=1.0)


def weather(name, fog=1.0):
    """A copy of preset `name` with its haze scaled by `fog` (0 = none,
    1 = the preset's own, higher = thicker; the compositor clamps the haze
    at full)."""
    w = dict(PRESETS[name])
    w["mist"] = w["mist"] * fog
    w.setdefault("rain_rings", 1.0 if w["rain"] else 0.0)
    w.setdefault("lanterns", 0.0)
    return w

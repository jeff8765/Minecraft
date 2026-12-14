"""Rival colonies: other ant colonies out in the world that YOU can raid. Loaded by tools/make_ants.py;
the script side is scripts/rivals.js (where the colonies are, how many guards come, what you win).

    - rival guards: an ants:ant of any kind that rushes out of its nest at you and your ants
    - your colony ants (and ants called with the Alarm Scent) fight rival guards
    - the rival queen is an ants:queen with the tag ants_rival; nobody can hurt her (see raids_gen.extend_queen)

This module must come AFTER raids_gen in FEATURE_NAMES: it adds its groups to the raiders' lists.
"""
from . import jobs_gen, raids_gen
from .species import KEYS

# ---------------------------------------------------------------- things you can tune
GUARD_SMELLS = 18      # blocks: a rival guard goes for an ant player or a colony ant this close, walls or not
COLONY_SEES = 8        # blocks: your colony ants go for a rival guard they can see this close (as for wild ants)
# ----------------------------------------------------------------------------------------

RIVAL_GROUPS = [f"ants:rival_{k}" for k in KEYS]
family = raids_gen.family


def extend_ant(ent):
    groups, events = ent["component_groups"], ent["events"]
    sp_groups = [f"ants:sp_{k}" for k in KEYS]
    side_groups = [f"ants:{side}_{k}" for side in ("wild", "colony") for k in KEYS]
    job_groups = [g for g in jobs_gen.JOB_GROUPS if g in groups]
    others = raids_gen.RAIDER_GROUPS + list(raids_gen.THIEF_STEPS)

    # ---- the guards
    for k in KEYS:
        groups[f"ants:rival_{k}"] = {
            "minecraft:type_family": {"family": ["ant", "ant_rival", f"ant_{k}", "mob"]},
            "minecraft:follow_range": {"value": 32, "max": 32},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 3, "reselect_targets": True, "must_see": False, "within_radius": float(GUARD_SMELLS + 2),
                "entity_types": [{"max_dist": GUARD_SMELLS, "must_see": False, "filters": {"any_of": [
                    family("player"),
                    {"all_of": [family("ant_colony"), family("ant_queen", operator="!=")]}]}}]},
            "minecraft:persistent": {},
        }
        keep = {f"ants:sp_{k}", f"ants:rival_{k}"}
        events[f"ants:rival_{k}"] = {"sequence": [
            {"remove": {"component_groups": [g for g in sp_groups + side_groups + others + RIVAL_GROUPS + job_groups
                                             if g not in keep]}},
            {"add": {"component_groups": sorted(keep)}},
            {"set_property": {"ants:type": KEYS.index(k) + 1}},
        ]}

    # ---- a wild, colony or raider ant is never a rival guard at the same time
    for name, ev in events.items():
        if name.startswith(("ants:wild_", "ants:colony_", "ants:raider_")) and "sequence" in ev:
            ev["sequence"][0]["remove"]["component_groups"] += RIVAL_GROUPS

    # ---- your ants fight rival guards: on their own (like wild ants), and when the alarm calls them
    for k in KEYS:
        target = groups[f"ants:colony_{k}"]["minecraft:behavior.nearest_attackable_target"]
        target["entity_types"].append({"max_dist": COLONY_SEES, "filters": family("ant_rival")})
    rally = groups["ants:rally"]["minecraft:behavior.nearest_prioritized_attackable_target"]
    rally["entity_types"][0]["filters"] = {"any_of": [family("ant_raider"), family("ant_rival")]}

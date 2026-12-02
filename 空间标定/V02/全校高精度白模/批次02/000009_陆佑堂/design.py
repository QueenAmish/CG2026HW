"""Approved review basis and the plans expressed about the building centre."""

import json
from pathlib import Path

import numpy as np
from shapely.geometry import box

from kit import Registry

ROOT = Path(__file__).resolve().parent
E = json.loads((ROOT / "evidence.json").read_text(encoding="utf-8"))
C = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8"))
PREVIEW = E["geometry_preview_candidate"]
BASIS = E["geometry_basis"]
EAST = np.asarray(BASIS["x_hat_east_longitudinal"])
NORTH = np.asarray(BASIS["y_hat_north"])
CENTRE_Y_IN_REVIEW = -9.993
ORIGIN = np.asarray(BASIS["origin_north_edge_midpoint_xy_m"]) + CENTRE_Y_IN_REVIEW * NORTH
Z = PREVIEW["level_design_display_z_m"]
L1, L2, L3, L4, L5 = Z.values()
A, B = np.array(PREVIEW["wall_candidate_width_depth_m"]) / 2
ROOF_X, ROOF_Y = np.array(PREVIEW["roof_eave_envelope_width_depth_m"]) / 2
OCCUPIED_X, OCCUPIED_Y = np.array(PREVIEW["upper_occupied_roof_zone_candidate_m"]) / 2
MAX_EAVE, CREST = PREVIEW["main_eave_display_z_m"], PREVIEW["main_ridge_display_z_m"]
WALL_THICK = .42
INNER_X, INNER_Y = 18.19, 6.45
TOE, LANDING, LANDING_HALF = 22.62, 21.60, 1.73
STEPS = PREVIEW["east_stair_riser_count_working"]
STAIR_CENTRES = (-15.30, 14.75)
STAIR_HALF_WIDTH = 1.495
STAIR_V0, STAIR_TURN, STAIR_V1 = 1.70, 4.78, 6.18
PITCH_X = 18.57
PITCH_Y = 5.48
FROZEN = "SRC/osm_v01/way/300957337"
TIN = "V01/校园显示地形"
DESIGN_NOTE = "LY-01"
FACADE_SOURCES = ("LY-03", "LY-04", "LY-06", "LY-07")
DEMO_SOURCES = ("LY-03", "LY-12", "LY-15", "LY-16", "LY-17")
FIFTH_SOURCES = ("LY-12", "LY-13")
FOOTPRINT = box(-A, -B, A, B)
ENTRY = box(A-.014, -LANDING_HALF, LANDING, LANDING_HALF)


def warp(world):
    V = np.asarray(world) - ORIGIN
    return np.stack([V @ EAST, V @ NORTH], axis=-1)


def registry():
    return Registry(ORIGIN, EAST, NORTH)

"""Room envelopes and reserved paths for the 275 display plan, dimensions in metres."""

import math


ORIGIN = (65.0, -255.5)
ANGLE = -12.10
COS = math.cos(math.radians(ANGLE))
SIN = math.sin(math.radians(ANGLE))
TRANSFORM = {'translation': ORIGIN, 'u': (COS, SIN), 'v': (-SIN, COS)}
NORTH_CORRIDOR = 9.73
SOUTH_CORRIDOR = -11.81
CENTRAL_CORRIDOR = -0.76

STAIRS = {
    'N': {'bounds': (10.13, 10.68, 18.79, 15.16), 'opening_side': 'south', 'corridor_y': NORTH_CORRIDOR},
    'S': {'bounds': (-19.58, -18.23, -10.98, -13.08), 'opening_side': 'north', 'corridor_y': SOUTH_CORRIDOR},
}

PUBLIC_ROOMS = {
    'L1': [
        ('105', '105 · 重点实验室协同工作', 'analysis', (-20.65, 10.90, -12.50, 16.60), 'south', ('WK-L1-WORK',)),
        ('106', '106 · 数据分析室', 'analysis', (-12.36, 10.90, -4.32, 16.70), 'south', ('WK-L1-WORK',)),
        ('108', '108 · 多媒体课室', 'classroom', (-4.18, 10.90, 9.54, 16.83), 'south', ('WK-L1-MEDIA', 'WK-OLD')),
        ('109', '109 · 资料与共享工位', 'analysis', (-10.61, -19.98, -.38, -13.07), 'north', ('WK-L1-WORK',)),
        ('111', '111 · 会客和教务', 'discussion', (1.26, -19.96, 10.33, -13.10), 'north', ('WK-L1-111',)),
    ],
    'L2': [
        ('223', '223 · 60 座课室', 'classroom60', (-20.75, 10.91, -4.49, 16.82), 'south', ('WK-CAP26', 'WK-CAP24')),
        ('225', '225 · 讲学厅', 'hall225', (17.20, -8.83, 30.85, 6.54), 'north', ('WK-CAP26', 'WK-CAP24', 'WK-P225-R', 'WK-P225-F')),
    ],
    'L3': [
        ('307', '307 · 会议室', 'room307', (-21.09, 10.90, -8.93, 16.80), 'south', ('WK-P307-22', 'WK-P307-25', 'WK-P307-18', 'WK-CAP26')),
        ('310', '310 · 书墙会议室', 'room310', (-8.78, 10.90, 8.98, 16.86), 'south', ('WK-P310', 'WK-CAP26')),
    ],
    'L4': [
        ('401', '401 · 会议室', 'room401', (-20.80, 10.90, -8.63, 16.84), 'south', ('WK-P401',)),
        ('421', '421 · 办公室', 'office', (19.18, 10.90, 25.48, 15.48), 'south', ('WK-L4-421',)),
    ],
    'L5': [
        ('501', '501 · 教工之家', 'room501', (-20.83, 10.90, -7.50, 16.89), 'south', ('WK-P501',)),
        ('531', '531 · 第一会议室', 'discussion', (-10.65, -18.23, 4.43, -13.08), 'north', ('WK-L5-531',)),
    ],
    'L6': [
        ('624', '624 · 讲学厅', 'hall624', (-10.58, -18.21, 11.26, -13.09), 'north', ('WK-P624', 'WK-L6-L8')),
    ],
    'L7': [
        ('708', '708 · 研究办公', 'office', (-20.25, 10.71, -13.30, 15.30), 'south', ('WK-L7-708',)),
        ('715', '715 · 学术研讨', 'discussion', (-10.62, -18.27, 4.60, -13.16), 'north', ('WK-L7-715',)),
    ],
    'L8': [
        ('811', '811 · 讲学厅', 'hall811', (-10.64, -18.24, 11.56, -13.14), 'north', ('WK-L8-811', 'WK-L6-L8')),
        ('R8-PH', '八楼马哲研究讨论', 'discussion', (-15.57, 10.71, -3.42, 15.36), 'south', ('WK-L8-RESEARCH',)),
    ],
}

GENERIC_TYPES = {
    'L1': ('reception', 'archive', 'office', 'service', 'studio', 'resources'),
    'L2': ('resources', 'service', 'discussion', 'classroom', 'reading', 'office'),
    'L3': ('archive', 'study', 'office', 'discussion', 'resources', 'service'),
    'L4': ('seminar', 'office', 'archive', 'study', 'service', 'resources'),
    'L5': ('reading', 'office', 'study', 'discussion', 'archive', 'service'),
    'L6': ('office', 'seminar', 'resources', 'reading', 'archive', 'service'),
    'L7': ('archive', 'study', 'office', 'resources', 'service'),
    'L8': ('reception', 'reading', 'office', 'study', 'resources', 'service'),
}

TYPE_NAMES = {'archive': '档案与图文资料', 'classroom': '教学空间', 'discussion': '协作会议',
              'office': '日常办公', 'reading': '阅读室', 'reception': '访客与等候', 'resources': '设备资料室',
              'seminar': '专题研讨', 'service': '公共洗手间', 'studio': '教师备课与教研', 'study': '小组研习'}


def world(x, y, z=0.0):
    return (ORIGIN[0] + COS*x - SIN*y, ORIGIN[1] + SIN*x + COS*y, z)


def local(x, y, z=0.0):
    u, v = x - ORIGIN[0], y - ORIGIN[1]
    return (u*COS + v*SIN, -u*SIN + v*COS, z)


def door_width(room):
    return 1.65 if room['type'].startswith('hall') else 1.15 if room['sources'] else 1.00


def door_xy(room):
    x0, y0, x1, y1 = room['bounds']
    if room['type'] == 'hall225':
        return (x0 + 4.03, y1)
    if room['type'] in ('hall624', 'hall811'):
        return (x0 + 2.35, y1)
    if room['door'] == 'south':
        return (x0 + min(1.42, (x1-x0)*.40), y0)
    if room['door'] == 'north':
        return (x0 + min(1.42, (x1-x0)*.40), y1)
    return (x0 if room['door'] == 'west' else x1, (y0+y1)*.5)

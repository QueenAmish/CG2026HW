"""Bilinear reference frame whose four corners are the frozen campus outline."""

from math import dist


class BuildingFrame:
    def __init__(self, plan):
        if plan["type"] != "Polygon" or len(plan["coordinates"]) != 1:
            raise ValueError("宿舍输入需使用本栋无内环冻结四边形")
        self.corners = plan["coordinates"][0][:-1]
        if len(self.corners) != 4:
            raise ValueError("需要保持四个独立冻结角点")
        a, b, c, d = self.corners
        self.length = (dist(a, b) + dist(d, c)) / 2
        self.depth = (dist(a, d) + dist(b, c)) / 2
        self.long = [(b[i] - a[i]) / self.length for i in (0, 1)]
        self.cross = [(d[i] - a[i]) / self.depth for i in (0, 1)]
        self.twist = [a[i] - b[i] + c[i] - d[i] for i in (0, 1)]
        if not (self.long[0] > .95 and self.cross[1] > .95):
            raise ValueError("冻结角点需依西南、东南、东北、西北排序")

    def xy(self, u, v):
        a = self.corners[0]
        s = u * v / (self.length * self.depth)
        return tuple(a[i] + u * self.long[i] + v * self.cross[i] + s * self.twist[i] for i in (0, 1))

    def xyz(self, xyz):
        return (*self.xy(xyz[0], xyz[1]), xyz[2])

    def uv(self, x, y):
        a = self.corners[0]
        u = self.long[0] * (x - a[0]) + self.long[1] * (y - a[1])
        v = self.cross[0] * (x - a[0]) + self.cross[1] * (y - a[1])
        area = self.length * self.depth
        for _ in range(4):
            xi, yi = self.xy(u, v)
            x_u, y_u = (self.long[i] + v * self.twist[i] / area for i in (0, 1))
            x_v, y_v = (self.cross[i] + u * self.twist[i] / area for i in (0, 1))
            det = x_u * y_v - x_v * y_u
            u += ((x - xi) * y_v - (y - yi) * x_v) / det
            v += ((y - yi) * x_u - (x - xi) * y_u) / det
        return u, v

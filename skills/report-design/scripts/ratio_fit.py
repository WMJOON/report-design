"""Ratio fit shared by SVG and native diagrams (v0.9.10 SVG, v0.9.11 native).

A diagram is laid out at the layout ladder (100%). When a measure overflows (a height, a line count, a text wider than
its box), the text scale that fits is computed as a ratio, available / needed, and the diagram is laid out again and
measured again. Wrapping makes size non-linear in the text scale: when the same measure overflows again, its two
measurements give needed = fixed part + scaled part and the scale where needed = available. At most FIT_PASSES
re-layouts; no search. The floor is LABEL_MIN_PT text: the floor scale is tried once, then the caller reports an error.
"""

LABEL_MIN_PT = 4.0
FIT_PASSES = 3


class FitOverflow(ValueError):
    """An overflow that a smaller text solves: `need` and `avail` (pt) of the measure that broke."""

    def __init__(self, msg, need, avail, kind="width"):
        super().__init__(msg)
        self.need, self.avail, self.kind = float(need), float(avail), kind  # kind "height": a figure-height limit (pt)


class RatioFit:
    """The text scale of one diagram while it is fitted. `scale` starts at 1.0 (layout size) and only goes down."""

    def __init__(self, passes=FIT_PASSES):
        self.passes, self.max_passes = 0, passes
        self.scale, self.at_floor, self.prev, self.log = 1.0, False, None, []

    def floor(self, exc):
        """A LabelFloorError at self.scale: try the floor scale once. False when that is not possible (the label=NN% alone
        is below the floor, or the floor was already tried): the caller re-raises."""
        if self.scale >= 1.0 or self.at_floor:
            return False
        self.scale, self.at_floor = self.scale * LABEL_MIN_PT / exc.min_pt * 1.0005, True
        self.passes += 1
        return True

    def overflow(self, ratio, meas=None):
        """The figure overflows at self.scale by `ratio` = available / needed; `meas` = (name, need, avail) of the measure.
        Sets the next scale and returns True, or returns False when the passes or the floor are used up (caller errors)."""
        if self.at_floor or self.passes >= self.max_passes:
            return False
        self.passes += 1
        s = self.scale
        new = s * min(ratio, 0.98)  # a ratio >= 1 (break waste) must still make progress
        prev = self.prev
        if meas and prev and prev[1] == meas[0] and abs(prev[0] - s) > 1e-6 and prev[2] - meas[1] > 1e-6:
            # the same measure overflowed again: part of it does not scale with the text (padding, legend, a wrapped
            # line). The two measurements give need = a + b x scale; take the scale where need = avail.
            slope = (prev[2] - meas[1]) / (prev[0] - s)
            new = min(new, s + (meas[2] - meas[1]) / slope)
        self.log.append(f"{s:.0%}->{new:.0%}")
        self.prev = (s, meas[0], meas[1]) if meas else None
        self.scale = max(new, 0.05) * 0.998
        return True

    def note(self, what, version):
        """stderr line for a fitted diagram, or None at 100%."""
        if self.scale >= 1.0:
            return None
        n = self.passes
        return (f"{what}: text fitted to {self.scale:.0%} of the layout size "
                f"({n} ratio step{'s' if n != 1 else ''}: {', '.join(self.log)}, {version})")

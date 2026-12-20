"""Experimental UIKit-like hit testing, subject to native conformance."""
from dataclasses import dataclass,field
from geometry import View

@dataclass(eq=False)
class HitView:
    name: str
    geometry: View
    hidden: bool=False
    interactive: bool=True
    alpha: float=1.0
    children: list=field(default_factory=list)
    def add(self,child):
        if child.geometry.parent is not self.geometry:
            raise ValueError("geometry hierarchy mismatch")
        if child in self.children:
            raise ValueError("duplicate child")
        self.children.append(child)
    def hit(self,point):
        if self.hidden or not self.interactive or self.alpha <= 0.01:
            return None
        x,y=point
        ox,oy=self.geometry.origin
        w,h=self.geometry.size
        if not (ox<=x<ox+w and oy<=y<oy+h):
            return None
        for child in reversed(self.children):
            local=self.geometry.convert(point,child.geometry)
            result=child.hit(local)
            if result is not None:
                return result
        return self

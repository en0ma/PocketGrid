"""Independent 2D layer geometry; no presentation tree or 3D transforms."""
from dataclasses import dataclass
from geometry import Affine,translation

@dataclass(eq=False)
class Layer:
    position: tuple
    size: tuple
    origin: tuple=(0,0)
    anchor: tuple=(0.5,0.5)
    transform: Affine=Affine()
    parent: "Layer | None"=None
    def world(self):
        result=Affine()
        node=self
        seen=set()
        while node is not None:
            if node in seen: raise ValueError("cyclic layer hierarchy")
            seen.add(node)
            x,y=node.origin
            w,h=node.size
            ax,ay=node.anchor
            local=translation(*node.position).compose(node.transform).compose(translation(-x-w*ax,-y-h*ay))
            result=local.compose(result)
            node=node.parent
        return result
    def convert(self,p,target):
        return target.world().inverse().apply(self.world().apply(p))

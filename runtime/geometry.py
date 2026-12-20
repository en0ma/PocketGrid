"""Original affine geometry reference implementation, in logical points."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Affine:
    a: float=1
    b: float=0
    c: float=0
    d: float=1
    tx: float=0
    ty: float=0
    def apply(self,p):
        x,y=p
        return (self.a*x+self.c*y+self.tx,self.b*x+self.d*y+self.ty)
    def compose(self,o):
        return Affine(self.a*o.a+self.c*o.b,self.b*o.a+self.d*o.b,
                      self.a*o.c+self.c*o.d,self.b*o.c+self.d*o.d,
                      *self.apply((o.tx,o.ty)))
    def inverse(self):
        det=self.a*self.d-self.b*self.c
        if not math.isfinite(det) or det==0:
            raise ValueError("noninvertible transform")
        a,b,c,d=self.d/det,-self.b/det,-self.c/det,self.a/det
        return Affine(a,b,c,d,-a*self.tx-c*self.ty,-b*self.tx-d*self.ty)

def translation(x,y):
    return Affine(tx=x,ty=y)

@dataclass(eq=False)
class View:
    center: tuple
    size: tuple
    origin: tuple=(0,0)
    transform: Affine=Affine()
    parent: "View | None"=None
    def world(self):
        result=Affine()
        node=self
        seen=set()
        while node is not None:
            if node in seen: raise ValueError("cyclic hierarchy")
            seen.add(node)
            x,y=node.origin
            w,h=node.size
            local=translation(*node.center).compose(node.transform).compose(translation(-x-w/2,-y-h/2))
            result=local.compose(result)
            node=node.parent
        return result
    def convert(self,p,target):
        return target.world().inverse().apply(self.world().apply(p))

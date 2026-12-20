"""Small independent layout primitives, not a general constraint solver."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    width: float
    height: float

def flexible_size(frame,old_size,new_size,flex_width=True,flex_height=True):
    dw=new_size[0]-old_size[0] if flex_width else 0
    dh=new_size[1]-old_size[1] if flex_height else 0
    return Rect(frame.x,frame.y,max(0,frame.width+dw),max(0,frame.height+dh))

def horizontal_insets_center_y(size,leading,trailing,height):
    return Rect(leading,(size[1]-height)/2,max(0,size[0]-leading-trailing),height)

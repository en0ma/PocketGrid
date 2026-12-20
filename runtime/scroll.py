"""Experimental scroll geometry; no gesture or animation physics."""
from dataclasses import dataclass

@dataclass
class ScrollView:
    viewport: tuple
    content: tuple
    offset: tuple=(0,0)
    insets: tuple=(0,0,0,0) # top,left,bottom,right
    def set_offset(self,x,y):
        self.offset=(x,y)
    def clamp(self,x,y):
        top,left,bottom,right=self.insets
        w,h=self.viewport
        cw,ch=self.content
        return (min(max(x,-left),max(-left,cw-w+right)),
                min(max(y,-top),max(-top,ch-h+bottom)))
    def set_insets(self,top,left,bottom,right):
        self.insets=(top,left,bottom,right)
        self.offset=self.clamp(*self.offset)
    def reveal(self,x,y,w,h):
        ox,oy=self.offset
        top,left,bottom,right=self.insets
        vw,vh=self.viewport
        if x<ox+left: ox=x-left
        elif x+w>ox+vw-right: ox=x+w-vw+right
        if y<oy+top: oy=y-top
        elif y+h>oy+vh-bottom: oy=y+h-vh+bottom
        self.offset=self.clamp(ox,oy)
    @property
    def bounds_origin(self):
        return self.offset

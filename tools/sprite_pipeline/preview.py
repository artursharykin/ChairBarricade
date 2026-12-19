import sys, os; sys.path.insert(0, os.path.expanduser('~/work'))
from tilt import *
def ghost(draw, edge):
    # tile diamond + translucent door on given edge, door height 2.0 tiles
    pts = [(64,192),(128,224),(64,256),(0,224)]
    draw.polygon(pts, outline=(120,160,120,255))
    a, b = ((64,192),(128,224)) if edge=='N' else ((0,224),(64,192)) if edge=='W' else ((0,224),(64,256)) if edge=='S' else ((64,256),(128,224))
    h = 2.0*ZPX
    draw.polygon([a, b, (b[0], b[1]-h), (a[0], a[1]-h)], fill=(90,140,200,70), outline=(90,140,200,200))
def panel(spr, edge, front=False):
    bg = Image.new('RGBA', (128,256), (55,55,55,255)); g = Image.new('RGBA',(128,256),(0,0,0,0))
    ghost(ImageDraw.Draw(g), edge)
    if front: bg.alpha_composite(spr); bg.alpha_composite(g)
    else: bg.alpha_composite(g); bg.alpha_composite(spr)
    return bg

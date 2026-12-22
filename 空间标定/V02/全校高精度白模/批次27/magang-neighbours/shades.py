"""Project-scale procedural materials and their neutral inspection counterparts."""
import bpy
# sRGB, roughness, metallic, neutral inspection value.
PAL={
 'glaze':('356D60',.39,.06,.57),'patina':('4D7D70',.49,.053,.596),'amber':('9E8051',.66,.01,.663),'kiln':('976842',.701,0,.659),
 'brick':('A86553',.82,0,.65),'brickX':('9F6653',.80,0,.64),'red':('8D5142',.77,0,.61),'clay':('AF7760',.79,0,.69),
 'band':('D2C7B1',.78,0,.79),'reveal':('C9BDA9',.73,0,.75),'plinth':('817F72',.81,0,.53),'stone':('AAA89C',.74,0,.66),
 'sill':('C8BEA4',.68,0,.73),'pave':('B6AE9D',.82,0,.54),'grass':('AAB598',.98,0,.46),'context':('CABFAF',.88,0,.67),
 'tile':('DDDBCC',.46,0,.78),'wet':('BAD0C8',.4,0,.70),'plaster':('EBE5D5',.79,0,.78),'roof':('53534D',.87,0,.49),
 'seam':('444740',.90,0,.40),'cap':('A59B85',.74,0,.70),'pebble':('737368',.80,0,.58),
 'iron':('355253',.57,.33,.38),'steel':('A1A59F',.35,.69,.61),'bronze':('B49151',.34,.60,.51),'sink':('9DA5A8',.29,.73,.61),
 'frame':('D5D4C7',.38,.20,.76),'green':('5B7169',.62,.10,.47),'pipe':('C6C2AC',.42,.12,.69),'ac':('D8D3BE',.60,.13,.75),
 'glass':('516976',.19,.25,.29),'tint':('6A8188',.24,.20,.35),'shade':('394547',.77,.02,.25),'mesh':('667473',.62,.32,.42),
 'walnut':('684638',.62,0,.46),'teak':('8E6249',.48,0,.55),'oak':('AE835C',.52,0,.65),'birch':('D2B084',.47,0,.73),'wool':('87948C',.81,0,.57),
 'linen':('DFD6BD',.80,0,.79),'mint':('89A4A0',.80,0,.64),'blue':('597387',.84,0,.54),'rose':('AC7366',.81,0,.56),'olive':('869363',.86,0,.56),
 'paper':('EEE8D4',.63,0,.83),'china':('F3EDDC',.26,.02,.83),'book':('8C483A',.71,0,.51),'book2':('426362',.66,0,.45),'book3':('8B8657',.67,0,.60),
 'lamp':('F6E6BE',.39,.04,.87),'rubber':('262F2D',.61,0,.28),'letter':('EBDFBB',.54,.12,.82),'enamel':('224F63',.44,.15,.36)}
def rgb(code):
 return tuple((((x/255+.055)/1.055)**2.4 if x>10 else x/(255*12.92))for x in bytes.fromhex(code))
def neutral(k):
 key='白模 · '+k
 if key in bpy.data.materials:return bpy.data.materials[key]
 m=bpy.data.materials.new(key);v=PAL[k][3];m.diffuse_color=(v,v,v,1);m.roughness=.75;return m
def material(k,number):
 key=f'R172 · {number:06d} · {k}'
 if key in bpy.data.materials:return bpy.data.materials[key]
 m=bpy.data.materials.new(key);m.use_nodes=True
 nodes=m.node_tree.nodes;link=m.node_tree.links.new
 def node(typ,x,y):
  t=nodes.new('ShaderNode'+typ);t.location=(x,y);return t
 bs=nodes.get('Principled BSDF');bs.location=(415,50);nodes.get('Material Output').location=(775,50)
 color,rough,metal,v=PAL[k];c=rgb(color)
 def tint(mul):return tuple(min(1,max(0,z*mul))for z in c)+(1.,)
 mat_scale={87:.926,100:.969,112:1.018}[number]
 if k in {'roof','red','clay','brick','brickX'}:c=tuple(x*mat_scale for x in c)
 bs.inputs['Base Color'].default_value=tint(1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
 m.diffuse_color=tint(1);m.roughness=rough;m.metallic=metal
 if k in {'glass','tint'}:
  bs.inputs['IOR'].default_value=1.50;bs.inputs['Transmission Weight'].default_value=.25
  bs.inputs['Coat Weight'].default_value=.26;bs.inputs['Coat Roughness'].default_value=.15
  bs.inputs['Alpha'].default_value=.84 if k=='glass'else .72;m.diffuse_color=tint(1)[:3]+(.81,)
 if k in {'brick','brickX','band','reveal','stone','plinth','roof','pebble','cap','sill','red','clay','plaster','teak','oak','birch','walnut','tile','wet','linen','wool','rose','blue','olive','mint','green','frame','pipe','iron','ac'}:
  hard=k in {'brick','brickX','band','reveal','stone','plinth','roof','pebble','cap','sill','red','clay'}
  brick=k in {'brick','brickX'}
  tc=node('TexCoord',-1340,75);vec=tc.outputs['Object']
  noise=node('TexNoise',-895,-50);noise.inputs['Scale'].default_value=1.12 if hard else 5.4
  noise.inputs['Detail'].default_value=4.5;noise.inputs['Roughness'].default_value=.68
  link(vec,noise.inputs['Vector'])
  mult=node('ValToRGB',-515,-40);ramp=mult.color_ramp
  ramp.elements[0].position=.22;ramp.elements[1].position=.73
  power=.26 if hard else .085
  ramp.elements[0].color=tint(1-power*1.45);ramp.elements[1].color=tint(1+power*.78)
  link(noise.outputs['Fac'],mult.inputs[0]);colorout=mult.outputs[0]
  grit=node('TexNoise',-868,-445);link(vec,grit.inputs['Vector'])
  grit.inputs['Scale'].default_value=43 if hard else 92;grit.inputs['Detail'].default_value=2.8
  stock=node('Bump',-142,-398);stock.inputs['Distance'].default_value=.006 if hard else .0018
  stock.inputs['Strength'].default_value=.31 if hard else .22;link(grit.outputs[0],stock.inputs['Height'])
  if brick:
   split=node('SeparateXYZ',-1120,420);link(vec,split.inputs[0])
   join=node('CombineXYZ',-924,444);link(split.outputs['Y'if k=='brickX'else'X'],join.inputs['X']);link(split.outputs['Z'],join.inputs['Y'])
   b=node('TexBrick',-676,610);link(join.outputs[0],b.inputs[0])
   b.offset=.5;b.offset_frequency=2
   for nm,val in [('Color1',(.74,.67,.65,1)),('Color2',(1.15,1.16,1.18,1)),('Mortar',(1.28,1.90,2.12,1)),('Scale',1.),('Brick Width',.248),('Row Height',.0735),('Mortar Size',.0041),('Mortar Smooth',.27)]:b.inputs[nm].default_value=val
   mix=node('MixRGB',-90,249);mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.93;link(colorout,mix.inputs[1]);link(b.outputs['Color'],mix.inputs[2]);colorout=mix.outputs[0]
   joint=node('Bump',114,-231);joint.invert=True;joint.inputs['Distance'].default_value=.005;joint.inputs['Strength'].default_value=.64
   link(b.outputs['Fac'],joint.inputs['Height']);link(stock.outputs[0],joint.inputs['Normal']);stock=joint
  link(colorout,bs.inputs['Base Color']);link(stock.outputs[0],bs.inputs['Normal'])
 return m


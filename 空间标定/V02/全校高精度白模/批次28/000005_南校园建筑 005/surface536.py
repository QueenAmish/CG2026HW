"""The untextured review set and the matching, self-contained scene set."""
P={
# sRGB, clay luminance, roughness, metal fraction, variation, relief in mm
'brick.0':('a35942',.69,.81,0,.20,.48),'brick.1':('a05a45',.68,.84,0,.20,.52),'brick.2':('a86551',.70,.84,0,.18,.44),
'brick.3':('95543f',.66,.82,0,.22,.43),'brick.4':('ae6c53',.71,.82,0,.23,.51),'brick.dark':('794232',.60,.8,0,.17,.44),
'clay.mortar':('ad9983',.585,.90,0,.19,.61),'trim':('d8cfbd',.855,.75,0,.15,.37),'stone':('a89f8e',.69,.78,0,.24,.6),
'basalt':('696a64',.52,.74,0,.19,.57),'sill':('b8b0a0',.79,.74,0,.16,.44),'step':('a69c8b',.69,.62,0,.21,.38),
'grout':('625d56',.45,.8,0,.16,.41),'terra':('c7bdab',.71,.51,0,.12,.15),'terra.border':('72695b',.55,.47,0,.19,.19),
'terra.step':('926047',.62,.64,0,.16,.26),'stud':('548074',.59,.48,0,.15,.24),'crackle':('517366',.58,.51,0,.15,.25),
'jade':('365b4e',.47,.35,0,.18,.17),'roof.0':('99876a',.63,.72,0,.25,.37),'roof.1':('a38b66',.67,.71,0,.17,.38),
'roof.2':('968462',.62,.77,0,.22,.39),'roof.3':('a18f6d',.65,.68,0,.28,.35),'roof.4':('988563',.64,.74,0,.23,.37),
'roof.bed':('655647',.47,.81,0,.2,.5),'oak':('855635',.59,.56,0,.20,.25),'beech':('b98452',.69,.48,0,.18,.12),
'case':('633d2b',.53,.57,0,.18,.2),'door':('6c3a29',.49,.54,0,.17,.19),'door.edge':('875039',.58,.48,0,.17,.15),
'plaster':('e7e1cf',.87,.82,0,.08,.19),'dado':('a9bcb2',.76,.68,0,.10,.15),'ceiling':('eee8da',.9,.84,0,.07,.13),
'steel':('383c3b',.39,.49,.61,.10,.13),'joinery':('45504b',.50,.52,.36,.15,.18),'nickel':('acada8',.68,.32,.84,.09,.06),
'brass':('bd9655',.67,.36,.78,.1,.09),'pipe':('8a806b',.64,.63,.28,.18,.26),'chalk':('f6f3df',.93,.7,0,.08,.12),
'board':('2b4940',.48,.78,0,.13,.22),'display':('243538',.345,.23,.16,.06,.03),'panel':('d2cfc2',.795,.58,.1,.1,.12),
'enamel':('235373',.42,.38,.1,.09,.09),'ink':('181c1b',.28,.63,.20,.08,.08),'canvas':('e6dfc9',.88,.77,0,.11,.15),
'fabric':('728a85',.64,.81,0,.20,.34),'light':('f9f1dc',.94,.4,.02,.03,.05),'safety':('266853',.46,.51,.18,.1,.09),
'red':('913a2b',.44,.54,.14,.1,.09),'glass':('9babb0',.71,.14,.14,.06,.06),
'source.grade':('797f57',.555,.96,0,.16,.78),'source.path':('92928b',.615,.86,0,.18,.47)
}
P.update({'paper.blue':('57778a',.56,.69,0,.12,.12),'stone.brick.0':('946f57',.58,.81,0,.18,.32),'stone.brick.1':('a87e60',.64,.77,0,.17,.38),'stone.brick.2':('a07c65',.63,.83,0,.22,.34),'stone.brick.3':('946d52',.58,.82,0,.18,.32),'stone.brick.4':('a77c62',.67,.75,0,.17,.27),'clay.mortar':('9d8a74',.51,.74,0,.26,.47),'ochre':('dcaf83',.8,.7,0,.15,.18),'range':('8a654a',.58,.65,0,.17,.19),'awning':('793439',.525,.82,0,.18,.31),'lead':('536750',.51,.71,0,.20,.37),'sheet':('968e7f',.56,.84,0,.24,.24),'gilt':('90734b',.56,.36,.54,.08,.11)})
for j,shade in enumerate(['627e70','536c60','6a7862','63786c','596f5f']):P[f'roof.{j}']=(shade,.616,.62,0,.19,.32)
P.update({'brick.silk':('a05f4b',.665,.79,0,.16,.33),'brick.ground':('764735',.465,.88,0,.25,.51),'mortar.old':('a28776',.55,.91,0,.14,.49),'oil':('503323',.366,.47,0,.18,.14),'iron':('4a4a3e',.407,.74,.4,.19,.25),'linen':('e7dfc2',.86,.95,0,.10,.08),'silk':('887f63',.63,.81,0,.22,.24),'ceramic':('9da898',.81,.36,0,.12,.17),'indigo':('3a5962',.442,.87,0,.21,.29)})
for j,c in enumerate(['746953','726955','706658','796d57','756955']):P['roof.'+str(j)]=(c,.58,.738,0,.285,.32)
for j,c in enumerate(['965744','955443','a3634f','80503c','a9634f']):P['brick.'+str(j)]=(c,.64+j*.012,.81,0,.188,.48)
P.update({
    "terracotta":("b56b4b",.51,.63,0,.16,.31),"ivory":("f2dfc6",.856,.67,0,.18,.32),
    "salt":("d0c8b6",.707,.77,0,.16,.3),"maroon":("773327",.43,.52,0,.16,.3),
    "vent":("253770",.44,.39,0,.17,.14),"green.edge":("2f6047",.503,.4,0,.235,.33),
    "cerulean":("205b63",.39,.45,.3,.03,.2),"tube":("414847",.36,.32,.57,.06,.08),
    "ivory.brick":("d4cebf",.82,.79,0,.14,.18),"honey":("d0a27e",.64,.87,0,.15,.42),
    "fascia":("553526",.347,.59,0,.16,.25),"greenwall":("23514c",.482,.47,0,.12,.25),
    "lens":("62a7ae",.416,.18,.31,.04,.05),"alloy":("919c9d",.618,.32,.62,.09,.16)})
for j,c in enumerate(['b67959','aa7252','976044','b17251','ab6245']):P['brick.'+str(j)]=(c,.628+j*.012,.807,0,.15,.41)
for j,c in enumerate(['366e4b','4d7958','446f50','427453','496e4a']):P['roof.'+str(j)]=(c,.594+j*.012,.582,0,.19,.23)
def linear(c):return c/12.92 if c<=.04045 else((c+.055)/1.055)**2.4
for i,c in enumerate(['b6fff5','63ffe1','2adbb9','1f9f8d','117065','0a4e4a','092627']):
    P['fringe.'+str(i)]=(c,.864-.079*i,.62,0.,.03,.03)
def rgb(code):return tuple(linear(int(code[i:i+2],16)/255)for i in [0,2,4])
def install(mat,id,color):
    shade,s,r,m,v,d=P[id]
    # Clay uses a deliberately neutral set of distinct surface values, with glazed openings remaining see-through.
    base=rgb(shade) if color else (s,s*.996,s*.984)
    mat.diffuse_color=(*base,1.);mat.roughness=r if color else .77
    mat.metallic=m if color else .0;mat.use_nodes=True
    nodes=mat.node_tree.nodes;nodes.clear();link=mat.node_tree.links.new
    def put(name,x,y):
        v=nodes.new('ShaderNode'+name);v.location=(x,y);return v
    dst=put('OutputMaterial',530,120)
    p=put('BsdfPrincipled',-25,100)
    p.inputs['Base Color'].default_value=(*base,1.)
    p.inputs['Roughness'].default_value=r if color else .74
    p.inputs['Metallic'].default_value=m if color else 0.
    p.inputs['Specular IOR Level'].default_value=.34 if color else .24
    if id=='lens'and color:
        p.inputs['Transmission Weight'].default_value=.934
        p.inputs['Metallic'].default_value=0.
        p.inputs['IOR'].default_value=1.522
        p.inputs['Base Color'].default_value=(.79,.948,.953,1.)
        p.inputs['Roughness'].default_value=.043
        link(p.outputs[0],dst.inputs['Surface'])
        return
    if id.startswith('fringe.'):
        step=int(id[-1])
        p.inputs['Emission Color'].default_value=(*base,1.)
        p.inputs['Emission Strength'].default_value=(2.3/(1+.63*step*step))if color else .06
    if id=='light':
        p.inputs['Emission Color'].default_value=(1.,.945,.809,1.)if color else(1.,1.,1.,1.)
        p.inputs['Emission Strength'].default_value=1.2 if color else .55
    if id=='glass':
        # A thin pane response keeps the real mullions and casements readable under daylight.
        p.inputs['Roughness'].default_value=.16 if color else .31
        tr=put('BsdfTransparent',-30,335);tr.inputs[0].default_value=(.985,.998,.99,1.)if color else(.99,.99,.99,1.)
        mix=put('MixShader',300,155);mix.inputs[0].default_value=.145 if color else .21
        link(tr.outputs[0],mix.inputs[1]);link(p.outputs[0],mix.inputs[2]);link(mix.outputs[0],dst.inputs[0])
        try:mat.surface_render_method='DITHERED'
        except Exception:pass
        return
    link(p.outputs[0],dst.inputs[0])
    if not color:return
    # World space avoids per-brick resets. Grain has a second, independent fine normal.
    src=put('NewGeometry',-1300,15)
    vec=put('VectorMath',-1050,-165);vec.operation='MULTIPLY'
    wood=id in ('oak','beech','case','door','door.edge')
    vec.inputs[1].default_value=(2.4,3.1,21.) if wood else (1.18,1.24,1.7)
    link(src.outputs['Position'],vec.inputs[0])
    noise=put('TexNoise',-795,170);noise.inputs['Scale'].default_value=1.15 if not wood else 2.2
    noise.inputs['Detail'].default_value=4.;noise.inputs['Roughness'].default_value=.71
    link(vec.outputs[0],noise.inputs[0])
    ramp=put('ValToRGB',-510,220)
    dark=tuple(c*(1-v)for c in base)
    bright=tuple(min(c*(1+v*.83),.99) for c in base)
    ramp.color_ramp.elements[0].position=.23;ramp.color_ramp.elements[1].position=.80
    ramp.color_ramp.elements[0].color=(*dark,1.);ramp.color_ramp.elements[1].color=(*bright,1.)
    if id.startswith('roof.'):
        low=ramp.color_ramp.elements.new(.14)
        low.color=(.72*dark[0],1.08*dark[1],.80*dark[2],1.)
    if id.startswith(('brick.','stone.brick.')) or id in ('stone','basalt'):
        darkened=put('MixRGB',-270,235);darkened.blend_type='MULTIPLY'
        z=put('SeparateXYZ',-1085,510)
        remap=put('MapRange',-730,505);remap.clamp=True
        remap.inputs['From Min'].default_value=17.03;remap.inputs['From Max'].default_value=18.55
        remap.inputs['To Min'].default_value=.69;remap.inputs['To Max'].default_value=.0
        darkened.inputs[2].default_value=(.48,.55,.48,1.)
        link(src.outputs['Position'],z.inputs[0]);link(z.outputs[2],remap.inputs[0]);link(remap.outputs[0],darkened.inputs[0]);link(ramp.outputs[0],darkened.inputs[1])
        link(darkened.outputs[0],p.inputs['Base Color'])
    elif id.startswith('roof.') or id in ('jade','stud','crackle'):
        # Uneven soiling on the envelope, shared across tiles in metre scale.
        cloud=put('TexNoise',-986,762);cloud.inputs['Scale'].default_value=.34
        cloud.inputs['Detail'].default_value=6.;cloud.inputs['Roughness'].default_value=.697
        link(src.outputs['Position'],cloud.inputs[0])
        aging=put('ValToRGB',-681,771)
        aging.color_ramp.interpolation='EASE'
        aging.color_ramp.elements[0].position=.43;aging.color_ramp.elements[1].position=.69
        aging.color_ramp.elements[0].color=(0,0,0,1);aging.color_ramp.elements[1].color=(.58,.58,.58,1)
        link(cloud.outputs[0],aging.inputs[0])
        patina=put('MixRGB',-247,344);patina.blend_type='MULTIPLY'
        patina.inputs[2].default_value=(.41,.55,.442,1.)if id.startswith('roof.')else(.58,.645,.563,1.)
        link(aging.outputs[0],patina.inputs[0]);link(ramp.outputs[0],patina.inputs[1])
        link(patina.outputs[0],p.inputs['Base Color'])
    else:link(ramp.outputs[0],p.inputs['Base Color'])
    link(noise.outputs[0],ramp.inputs[0])
    micro=put('TexNoise',-790,-150);micro.inputs['Scale'].default_value=8. if wood else(103. if m<.18 else 140.)
    micro.inputs['Detail'].default_value=2.;micro.inputs['Roughness'].default_value=.6
    link(vec.outputs[0],micro.inputs[0])
    bump=put('Bump',-280,-108);bump.inputs['Strength'].default_value=.26;bump.inputs['Distance'].default_value=.001*d
    link(micro.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
    micro_r=put('MapRange',-530,-340)
    micro_r.inputs['To Min'].default_value=max(0.,r-.08);micro_r.inputs['To Max'].default_value=min(1.,r+.08)
    link(micro.outputs[0],micro_r.inputs[0]);link(micro_r.outputs[0],p.inputs['Roughness'])


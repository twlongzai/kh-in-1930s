"""Sample only the unsewn area of the cloth scan, keeping the thread scale."""


def field(nt):
    if any(node.label=='Plain weave' for node in nt.nodes):
        return
    def node(name,x,y):
        n=nt.nodes.new('ShaderNode'+name)
        n.location=(x,y)
        return n
    link=nt.links.new
    # The fabric scan contains two finished seams across the tile.
    # Sample an uninterrupted swatch. Both the real turned seam and
    # each individual stitch now follow the moving pattern.
    coord_uv=node('TexCoord',-2450,280)
    separate=node('SeparateXYZ',-2250,280)
    link(coord_uv.outputs['UV'],separate.inputs[0])
    crop=node('Math',-2050,276)
    crop.operation='PINGPONG'
    crop.inputs[1].default_value=.394
    link(separate.outputs[0],crop.inputs[0])
    move=node('Math',-1850,276)
    move.operation='ADD'
    move.inputs[1].default_value=.476
    link(crop.outputs[0],move.inputs[0])
    sample=node('CombineXYZ',-1640,269)
    sample.label='Plain weave'
    link(move.outputs[0],sample.inputs[0])
    link(separate.outputs[1],sample.inputs[1])
    targets=[]
    for texture in nt.nodes:
        if texture.type=='TEX_IMAGE' and texture.image and 'denim_fabric_' in texture.image.name:
            targets.append(texture)
            link(sample.outputs[0],texture.inputs['Vector'])
    assert len(targets)==3,[t.name for t in targets]

import bpy
g=bpy.data.node_groups.new("node ports","GeometryNodeTree")
for kind in ['GeometryNodeImageTexture','GeometryNodeDistributePointsOnFaces','GeometryNodeSetID','GeometryNodeDeleteGeometry','FunctionNodeRandomValue','FunctionNodeRotateRotation','GeometryNodeInstanceOnPoints','GeometryNodeInputActiveCamera','GeometryNodeInputMeshFaceArea','GeometryNodeInputPosition','GeometryNodeObjectInfo','GeometryNodeSeparateComponents','GeometryNodeAttributeStatistic','ShaderNodeSeparateColor','FunctionNodeAlignRotationToVector','FunctionNodeEulerToRotation','GeometryNodeCollectionInfo']:
 try:
  n=g.nodes.new(kind)
  if kind=='FunctionNodeRandomValue':n.data_type='FLOAT'
  print(kind,[(i,a.name)for i,a in enumerate(n.inputs)if a.enabled],[(i,a.name)for i,a in enumerate(n.outputs)if a.enabled])
 except Exception as ex:print(kind,ex)

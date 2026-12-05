"""Ensayo local en una instancia de laboratorio de Blender. No guarda la escena."""
from array import array
from contextlib import ExitStack, contextmanager
import bpy


def _leer_malla(objeto):
    if (bpy.context.mode != "OBJECT" or objeto.type != "MESH" or objeto.mode != "OBJECT"
            or objeto.select_get() or bpy.context.view_layer.objects.active == objeto):
        raise ValueError("Se requiere una malla de fondo fuera de selección y edición")
    malla = objeto.data
    if (objeto.library or objeto.override_library or objeto.modifiers or objeto.vertex_groups
            or objeto.animation_data or malla.animation_data or malla.shape_keys or objeto.material_slots
            or malla.has_custom_normals):
        raise ValueError("El ensayo requiere geometría estática sin modificadores ni materiales")
    admitidos = {"position", ".edge_verts", ".corner_vert", ".corner_edge", ".select_vert",
                 ".select_edge", ".select_poly", "sharp_face", "material_index"}
    if any(a.name not in admitidos for a in malla.attributes):
        raise ValueError("La copia perdería atributos de la malla")
    # n-2 triángulos por polígono simple, sin construir la teselación todavía.
    triangulos = len(malla.loops) - 2 * len(malla.polygons)
    if not (3 <= len(malla.vertices) <= 1_000_000 and 2 <= triangulos <= 1_000_000):
        raise ValueError("Tamaño fuera de los límites del piloto")
    suave = malla.polygons[0].use_smooth
    if any(p.use_smooth != suave for p in malla.polygons):
        raise ValueError("El sombreado de las caras debe ser uniforme")
    malla.calc_loop_triangles()
    xyz = array("f", [0]) * (3 * len(malla.vertices))
    indices = array("i", [0]) * (3 * len(malla.loop_triangles))
    malla.vertices.foreach_get("co", xyz)
    malla.loop_triangles.foreach_get("vertices", indices)
    usados = bytearray(len(malla.vertices))
    for indice in indices:
        usados[indice] = 1
    if any(e.is_loose for e in malla.edges) or 0 in usados:
        raise ValueError("Hay aristas o vértices sueltos que la copia perdería")
    # Blender intercambia índices con signo. Todos son índices válidos de la malla.
    return xyz, array("I", indices), suave


@contextmanager
def ensayo_malla(objeto, simplificador, *, objetivo, error_maximo):
    """Instala una copia solo en vista. Al salir retira sus propios datos, incluso tras error."""
    xyz, indices, suave = _leer_malla(objeto)
    reducida = simplificador.reducir(xyz, indices, objetivo, error_maximo)
    if reducida is None:
        raise ValueError("La tolerancia geométrica impide reducir esta malla")
    puntos, caras, error = reducida
    with ExitStack() as limpieza:
        malla = bpy.data.meshes.new("Geoda LOD de ensayo")
        limpieza.callback(bpy.data.meshes.remove, malla)
        malla.vertices.add(len(puntos) // 3)
        malla.vertices.foreach_set("co", puntos)
        malla.loops.add(len(caras))
        malla.loops.foreach_set("vertex_index", array("i", caras))
        cantidad = len(caras) // 3
        malla.polygons.add(cantidad)
        malla.polygons.foreach_set("loop_start", array("i", range(0, len(caras), 3)))
        malla.polygons.foreach_set("use_smooth", [suave] * cantidad)
        malla.update(calc_edges=True)

        copia = bpy.data.objects.new("Geoda geometría temporal", malla)
        limpieza.callback(bpy.data.objects.remove, copia)
        grupo = bpy.data.node_groups.new("Geoda vista temporal", "GeometryNodeTree")
        limpieza.callback(bpy.data.node_groups.remove, grupo)
        grupo.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        info = grupo.nodes.new("GeometryNodeObjectInfo")
        info.inputs["Object"].default_value = copia
        salida = grupo.nodes.new("NodeGroupOutput")
        grupo.links.new(info.outputs["Geometry"], salida.inputs["Geometry"])
        modificador = objeto.modifiers.new("Geoda LOD de ensayo", "NODES")
        limpieza.callback(objeto.modifiers.remove, modificador)
        modificador.show_render = False
        modificador.show_in_editmode = False
        modificador.node_group = grupo
        yield {"original": len(indices) // 3, "copia": cantidad, "vertices_copia": len(puntos) // 3,
               "error_relativo": error}

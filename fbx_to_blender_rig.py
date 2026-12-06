"""FBX to Blender Rig by PlanetTzero.
Transfers Actions between compatible armatures; not a general retargeter.
Tested workflow: RGBMoCap FBX to MakeHuman, Blender 4.5.
"""

bl_info = {'name': 'FBX to Blender Rig', 'author': 'PlanetTzero', 'version': (0,2,0), 'blender': (4,5,0), 'location': 'View3D > Sidebar > FBX Rig', 'category': 'Animation', 'description': 'Transfer compatible FBX rig animations to XYZ Euler Blender rigs'}
import bpy
import math
from mathutils import Quaternion
from bpy.props import PointerProperty, BoolProperty


def armature_poll(self, obj):
    return obj.type == 'ARMATURE'


class FBXRIG_PG_settings(bpy.types.PropertyGroup):
    source: PointerProperty(name='Source (FBX)', type=bpy.types.Object, poll=armature_poll)
    target: PointerProperty(name='Target (Blender Rig)', type=bpy.types.Object, poll=armature_poll)
    fix_direction: BoolProperty(name='Fix 180° direction', default=False, description='Rotate root orientation and motion by 180 degrees (requires a bone named root)')


class FBXRIG_OT_apply(bpy.types.Operator):
    bl_idname = 'fbxrig.apply_animation'
    bl_label = 'Transfer FBX Animation'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        settings = context.scene.fbxrig_settings
        source, target = settings.source, settings.target
        if not source or not target or source == target:
            self.report({'ERROR'}, 'Select two different armatures.')
            return {'CANCELLED'}
        src = source.animation_data
        if not src or not src.action or not src.action_slot:
            self.report({'ERROR'}, 'Source has no active Action and slot.')
            return {'CANCELLED'}
        if settings.fix_direction and 'root' not in target.pose.bones:
            self.report({'ERROR'}, 'Target has no root bone.')
            return {'CANCELLED'}
        original = src.action
        slot_id = src.action_slot.identifier
        if original.get('mzero_rotation_format') == 'XYZ_EULER':
            self.report({'ERROR'}, 'Source is already converted to XYZ Euler. Use the original FBX.')
            return {'CANCELLED'}
        if settings.fix_direction and original.get('mzero_fixed_180', False):
            self.report({'ERROR'}, 'Source Action already has the 180 degree correction.')
            return {'CANCELLED'}
        missing = set(b.name for b in target.data.bones) - set(b.name for b in source.data.bones)
        if missing:
            self.report({'ERROR'}, 'Source is missing target bones: ' + ', '.join(sorted(missing)[:5]))
            return {'CANCELLED'}
        if any(p.rotation_mode != 'QUATERNION' for p in source.pose.bones if any(f.data_path == p.path_from_id('rotation_quaternion') for l in original.layers for st in l.strips for bag in [st.channelbag(src.action_slot)] if bag for f in bag.fcurves)):
            self.report({'ERROR'}, 'Source quaternion channels require quaternion bone modes.')
            return {'CANCELLED'}
        scene = context.scene
        old_frame, old_subframe = scene.frame_current, scene.frame_subframe
        dst = target.animation_data_create()
        if any(not t.mute for t in dst.nla_tracks):
            self.report({'ERROR'}, 'Mute target NLA tracks before applying.')
            return {'CANCELLED'}
        old_action, old_slot = dst.action, dst.action_slot
        old_modes = [(p, p.rotation_mode) for p in target.pose.bones]
        if any(mode not in {'XYZ', 'QUATERNION'} for p, mode in old_modes):
            self.report({'ERROR'}, 'Target must use XYZ Euler or Quaternion bone modes.')
            return {'CANCELLED'}
        action = None
        try:
            action = original.copy()
            action.name = original.name + ('_FBXRig_Fixed180' if settings.fix_direction else '_FBXRig')
            slot = next(s for s in action.slots if s.identifier == slot_id)
            dst.action = action
            dst.action_slot = slot
            for p in target.pose.bones:
                p.rotation_mode = 'QUATERNION'
            scene.frame_set(old_frame, subframe=old_subframe)
            context.view_layer.update()
            if settings.fix_direction:
                p = target.pose.bones['root']
                q = p.bone.matrix_local.to_quaternion()
                correction = q.inverted() @ Quaternion((0,0,1), math.pi) @ q
                start, end = map(float, action.frame_range)
                frames = sorted(set([start, end] + list(range(math.ceil(start), math.floor(end)+1))))
                samples = []
                for f in frames:
                    scene.frame_set(math.floor(f), subframe=f-math.floor(f))
                    samples.append((f, p.rotation_quaternion.copy(), p.location.copy()))
                origin = samples[0][2]
                previous = None
                for f, rot, pos in samples:
                    result = correction @ rot
                    if previous is not None and previous.dot(result) < 0:
                        result.negate()
                    previous = result.copy()
                    p.rotation_quaternion = result
                    p.location = origin + correction @ (pos-origin)
                    if not p.keyframe_insert(data_path='rotation_quaternion', frame=f):
                        raise RuntimeError('Could not insert root rotation key')
                    if not p.keyframe_insert(data_path='location', frame=f):
                        raise RuntimeError('Could not insert root location key')
                action['mzero_fixed_180'] = True
            # Sample quaternion channels before removing them from the copied Action.
            bag = next((strip.channelbag(slot) for layer in action.layers
                        for strip in layer.strips if strip.channelbag(slot)), None)
            if bag is None:
                raise RuntimeError('No animation channels in copied slot.')
            animated = [p for p in target.pose.bones if any(
                f.data_path == p.path_from_id('rotation_quaternion') for f in bag.fcurves)]
            start, end = map(float, action.frame_range)
            frames = sorted(set([start, end] + list(range(math.ceil(start), math.floor(end)+1))))
            samples = {p.name: [] for p in animated}
            previous = {}
            for f in frames:
                scene.frame_set(math.floor(f), subframe=f-math.floor(f))
                for p in animated:
                    quat = p.rotation_quaternion.normalized()
                    euler = (quat.to_euler('XYZ', previous[p.name])
                             if p.name in previous else quat.to_euler('XYZ'))
                    previous[p.name] = euler.copy()
                    samples[p.name].append((f, euler.copy()))
            paths = {p.path_from_id(prop) for p in animated
                     for prop in ('rotation_quaternion', 'rotation_euler')}
            for curve in list(bag.fcurves):
                if curve.data_path in paths:
                    bag.fcurves.remove(curve)
            for p in animated:
                path = p.path_from_id('rotation_euler')
                for axis in range(3):
                    curve = bag.fcurves.new(data_path=path, index=axis)
                    curve.keyframe_points.add(len(frames))
                    for key, (f, euler) in zip(curve.keyframe_points, samples[p.name]):
                        key.co = (f, euler[axis])
                        key.interpolation = 'LINEAR'
                    curve.update()
            for p in target.pose.bones:
                p.rotation_mode = 'XYZ'
            action['mzero_rotation_format'] = 'XYZ_EULER'
            action.use_fake_user = True
            scene.frame_set(old_frame, subframe=old_subframe)
            context.view_layer.update()
        except Exception as exc:
            dst.action = old_action
            if old_action and old_slot:
                dst.action_slot = old_slot
            for p, mode in old_modes:
                p.rotation_mode = mode
            if action and action.users == 0:
                bpy.data.actions.remove(action)
            scene.frame_set(old_frame, subframe=old_subframe)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, 'FBX Action transferred. Original Action preserved.')
        return {'FINISHED'}


class FBXRIG_PT_panel(bpy.types.Panel):
    bl_label = 'FBX to Blender Rig'
    bl_idname = 'FBXRIG_PT_mocap'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FBX Rig'

    def draw(self, context):
        layout = self.layout
        s = context.scene.fbxrig_settings
        layout.prop(s, 'source')
        layout.prop(s, 'target')
        layout.prop(s, 'fix_direction')
        layout.operator('fbxrig.apply_animation', icon='ACTION')
        layout.label(text='Creates a new Action.')
        layout.label(text='Output: XYZ Euler Action.', icon='INFO')
        layout.label(text='Compatible with XYZ Euler rigs.')


classes = (FBXRIG_PG_settings, FBXRIG_OT_apply, FBXRIG_PT_panel)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.fbxrig_settings = PointerProperty(type=FBXRIG_PG_settings)

def unregister():
    del bpy.types.Scene.fbxrig_settings
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)

if __name__ == '__main__':
    register()

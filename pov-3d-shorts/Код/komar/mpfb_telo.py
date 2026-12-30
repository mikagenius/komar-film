"""Голое тело мужчины из дополнения MPFB (MakeHuman, CC0). Уже сделано: Модели/chelovek/mpfb.blend. Запускать, только если нужен другой человек, и с установленным MPFB."""
import bpy,sys,os
import numpy as np
from mathutils import Vector
bpy.ops.preferences.addon_enable(module='bl_ext.user_default.mpfb')
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
S=os.path.normpath(os.path.dirname(os.path.abspath(__file__))+'/../../Модели/chelovek')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
m=dict(gender=1.,age=.58,muscle=.56,weight=.56,height=.55,proportions=.6,cupsize=.5,firmness=.5,race=dict(african=0.,asian=0.,caucasian=1.))
h=HumanService.create_human(macro_detail_dict=m,scale=.1)
print('PV',h.name,len(h.data.vertices),h.dimensions, [g.name for g in h.vertex_groups][:12])
r=HumanService.add_builtin_rig(h,'default'); print('PV',r,len(r.data.bones)); print('PV',[b.name for b in r.data.bones])
bpy.ops.wm.save_as_mainfile(filepath=S+'/mpfb.blend')

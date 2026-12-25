"""Stand-in for the blender program using the official bpy package: -b [file] --factory-startup --python-exit-code N -P script -- args."""
import sys, os, runpy, traceback
sys.argv[0] = "blender"
av = sys.argv[1:]; own = av[:av.index("--")] if "--" in av else av
import bpy
if "--version" in own: print("Blender", bpy.app.version_string); sys.exit()
code = 0; i = 0; fact = "--factory-startup" in own
bpy.ops.wm.read_factory_settings() if fact else None
while i < len(own):
    a = own[i]
    if a in ("-b", "--background", "--factory-startup"): pass
    elif a == "--python-exit-code": i += 1; code = int(own[i])
    elif a in ("-P", "--python"):
        i += 1; p = os.path.abspath(own[i]); 
        try: runpy.run_path(p, run_name="__main__")
        except SystemExit as e:
            sys.stdout.flush(); sys.stderr.flush()
            if e.code: print(e.code) if isinstance(e.code, str) else None; sys.stdout.flush(); os._exit(e.code if isinstance(e.code, int) else 1)
        except BaseException:
            traceback.print_exc()
            if code: sys.stdout.flush(); sys.stderr.flush(); os._exit(code)
    elif not a.startswith("-"): bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a))
    else: print("unsupported option", a); os._exit(2)
    i += 1
sys.stdout.flush(); sys.stderr.flush(); os._exit(0)

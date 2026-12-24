# the shoulder joint where a body has it: 3 to 4 cm under the skin of the shoulder, not 7. Plain numbers in cm, so a second run changes nothing. The elbow stays, the twist joints move along
import json
o=dict(upperarm_l=[12.849,1.061,110.808],upperarm_twist_01_l=[16.845,1.0,104.553],upperarm_twist_02_l=[20.841,.938,98.299],upperarm_r=[-12.265,1.061,110.808],upperarm_twist_01_r=[-16.261,1.0,104.553],upperarm_twist_02_r=[-20.257,.938,98.299])
json.dump(o,open('shj.json','w'))

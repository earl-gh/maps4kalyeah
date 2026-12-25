cat > _jobs <<'J'
CL=./clips_nf.js node film.js v45 1280 720 60 0 4
CL=./clips_nf.js node film.js v45 1280 720 60 1 4
CL=./clips_nf.js node film.js v45 1280 720 60 2 4
CL=./clips_nf.js node film.js v45 1280 720 60 3 4
node spin.js v45/a_turn.mp4 turn 6 "Narda" "Full turn"
node spin.js v45/b_face.mp4 face 5 "Glasses" "Thin metal frame, real glass"
node spin.js v45/c_waist.mp4 waist 5 "Shirt and pouch" "Loose thick cotton, pouch at the front right"
node spin.js v45/ca_hand.mp4 hand 7 "Hand" "Open hand to tight fist"
node spin.js v45/cb_grip.mp4 grip 4 "Grip" "Every finger closes round the handle"
node spin.js v45/d_jog.mp4 mv:0:60 3 "Combat jog" "Hair and skirt, side view"
node spin.js v45/e_run.mp4 mv:1:75 3 "Run" "Hair and skirt, side view"
J
xargs -d '\n' -P 4 -I{} bash -c '{}' < _jobs

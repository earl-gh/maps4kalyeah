using System.Collections.Generic;
using UnityEngine;

namespace Kalyeah.Characters.Narda
{
    /// <summary>
    /// Puts the live skirt, hair, pouch, arm clearance and joint volume on Narda after the Animator.
    /// Add it to the top object of the hero, the one that looks along +z. It finds the bones by name.
    /// The clips already hold a baked version of all of this, so the hero also looks right when this part is off or far away.
    /// </summary>
    [DefaultExecutionOrder(200)]
    [DisallowMultipleComponent]
    public sealed class NardaLiveParts : MonoBehaviour
    {
        [Tooltip("Renderers of LOD0 and LOD1. The live parts rest while none of them is on screen. Left empty, every skinned mesh of LOD0 and LOD1 is used.")]
        [SerializeField] SkinnedMeshRenderer[] nearMeshes;
        [Tooltip("What counts as ground for the hem. Left at nothing, the ground is flat at the height of this object.")]
        [SerializeField] LayerMask ground = default;
        [Tooltip("Keeps hands and slingshot out of the skirt when aim or a skill moves the arms.")]
        [SerializeField] bool armClearance = true;

        static readonly string[] ShapeNames = { "Fix_Knee_L", "Fix_Knee_R", "Fix_Elbow_L", "Fix_Elbow_R" };

        NardaMotion motion;
        Transform[] bones;
        Quaternion[] rest, restInverse;
        int firstCloth, upperL, lowerL, upperR, lowerR;
        readonly List<SkinnedMeshRenderer> shaped = new List<SkinnedMeshRenderer>();
        readonly List<int> shapeIndex = new List<int>();
        readonly Quaternion[] armRaw = new Quaternion[4], armSet = new Quaternion[4];
        readonly int[] armBones = new int[4];
        bool armTurned;
        Vector3 origin, lastPelvis;
        float scale, blend;
        bool ready, awakeLastFrame;

        void Awake()
        {
            if (nearMeshes == null || nearMeshes.Length == 0)
            {
                var found = new List<SkinnedMeshRenderer>();
                foreach (var m in GetComponentsInChildren<SkinnedMeshRenderer>(true))
                    if (m.name.EndsWith("LOD0") || m.name.EndsWith("LOD1")) found.Add(m);
                nearMeshes = found.ToArray();
            }
            ready = FindRig();
            if (!ready) enabled = false;
        }

        void OnEnable() { awakeLastFrame = false; blend = 0; }

        bool FindRig()
        {
            string[] names = NardaRigData.Names;
            var byName = new Dictionary<string, Transform>();
            foreach (var t in GetComponentsInChildren<Transform>(true)) if (!byName.ContainsKey(t.name)) byName.Add(t.name, t);
            // the rest pose comes from the mesh, so it is right even when the prefab stands in another pose
            var bind = new Dictionary<Transform, Matrix4x4>();
            Matrix4x4 toRoot = transform.worldToLocalMatrix;
            foreach (var m in nearMeshes)
            {
                if (m == null || m.sharedMesh == null) continue;
                Matrix4x4[] poses = m.sharedMesh.bindposes;
                Transform[] mb = m.bones;
                for (int i = 0; i < mb.Length && i < poses.Length; i++)
                    if (mb[i] != null && !bind.ContainsKey(mb[i])) bind.Add(mb[i], toRoot * m.transform.localToWorldMatrix * poses[i].inverse);
                for (int k = 0; k < 4; k++)
                {
                    int s = m.sharedMesh.GetBlendShapeIndex(ShapeNames[k]);
                    if (s < 0) continue;
                    shaped.Add(m); shapeIndex.Add(s * 4 + k);
                }
            }
            bones = new Transform[names.Length]; rest = new Quaternion[names.Length]; restInverse = new Quaternion[names.Length];
            var place = new Vector3[names.Length];
            for (int i = 0; i < names.Length; i++)
            {
                if (!byName.TryGetValue(names[i], out bones[i])) { Debug.LogError($"Narda live parts: bone {names[i]} is missing.", this); return false; }
                Matrix4x4 r = bind.TryGetValue(bones[i], out Matrix4x4 b) ? b : toRoot * bones[i].localToWorldMatrix;
                rest[i] = r.rotation; restInverse[i] = Quaternion.Inverse(rest[i]);
                place[i] = new Vector3(r.m03, r.m13, r.m23);
            }
            // motion cm for one unit of this rig. Every joint must then sit where the notes say, or axes and scale are not what this code expects
            float[] h = NardaRigData.Rest;
            float cm = h[2] / place[0].y, worst = 0;
            for (int i = 0; i < names.Length; i++) worst = Mathf.Max(worst, (place[i] * cm - new Vector3(-h[i * 3], h[i * 3 + 2], -h[i * 3 + 1])).magnitude);
            if (!(worst < 1.5f)) { Debug.LogError($"Narda live parts: the rig does not match, joints are up to {worst:F1} cm off. The baked clips stay in use.", this); return false; }
            scale = cm / transform.lossyScale.y;
            firstCloth = NardaRigData.SkirtStart;
            upperL = System.Array.IndexOf(names, "upperarm_l"); lowerL = upperL + 1;
            upperR = System.Array.IndexOf(names, "upperarm_r"); lowerR = upperR + 1;
            armBones[0] = upperL; armBones[1] = lowerL; armBones[2] = upperR; armBones[3] = lowerR;
            motion = new NardaMotion();
            return true;
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (!ready || dt <= 0) return;
            if (!OnScreen()) { awakeLastFrame = false; blend = 0; return; }
            UndoArms();
            Vector3 pelvis = bones[0].position;
            // a teleport or a return to the screen starts without old speed
            if (!awakeLastFrame || (pelvis - lastPelvis).sqrMagnitude * scale * scale > 300 * 300) { origin = transform.position; motion.Reset(); blend = 0; }
            awakeLastFrame = true;
            lastPelvis = pelvis;
            for (int i = 0; i < firstCloth; i++)
            {
                motion.P[i] = ToMotion(bones[i].position);
                motion.R[i] = ToMotion(bones[i].rotation * restInverse[i]);
            }
            FindGround(pelvis);
            motion.Step(dt);
            // parents come before children in the list, so every turn lands on a parent that is already in place
            blend = Mathf.Min(blend + dt * 8, 1);
            for (int i = firstCloth; i < bones.Length; i++)
            {
                Quaternion q = ToUnity(motion.R[i]) * rest[i];
                bones[i].rotation = blend < 1 ? Quaternion.Slerp(bones[i].rotation, q, blend) : q;
            }
            if (armClearance)
            {
                for (int k = 0; k < 4; k++) armRaw[k] = bones[armBones[k]].localRotation;
                Turn(0, upperL, lowerL); Turn(1, upperR, lowerR);
                for (int k = 0; k < 4; k++) armSet[k] = bones[armBones[k]].localRotation;
                armTurned = true;
            }
            for (int i = 0; i < shaped.Count; i++)
                shaped[i].SetBlendShapeWeight(shapeIndex[i] >> 2, Mathf.Clamp01(motion.Volume[shapeIndex[i] & 3]) * 100);
        }

        /// <summary>When nothing has moved an arm bone since the last picture, for example with the Animator off, the old turn is taken back first, so it never adds up.</summary>
        void UndoArms()
        {
            if (!armTurned) return;
            armTurned = false;
            for (int k = 0; k < 4; k++)
            {
                Transform t = bones[armBones[k]];
                Quaternion a = t.localRotation, b = armSet[k];
                if (a.x == b.x && a.y == b.y && a.z == b.z && a.w == b.w) t.localRotation = armRaw[k];
            }
        }

        bool OnScreen()
        {
            foreach (var m in nearMeshes) if (m != null && m.isVisible) return true;
            return false;
        }

        void Turn(int side, int upper, int lower)
        {
            NardaMotion.ArmTurn a = motion.Arm[side];
            if (a.Bend > .05f) bones[lower].rotation = ToUnity(a.Elbow) * bones[lower].rotation;
            if (a.Open > .05f) bones[upper].rotation = ToUnity(a.Shoulder) * bones[upper].rotation;
        }

        void FindGround(Vector3 pelvis)
        {
            Vector3 up = Vector3.up, at = new Vector3(pelvis.x, transform.position.y, pelvis.z);
            if (ground.value != 0)
            {
                float reach = 200 / scale;
                // too high above any ground: the hem hangs free
                if (Physics.Raycast(pelvis, Vector3.down, out RaycastHit hit, reach, ground, QueryTriggerInteraction.Ignore)) { at = hit.point; if (hit.normal.y > .5f) up = hit.normal; }
                else at.y = pelvis.y - reach;
            }
            NardaMotion.V3 p = ToMotion(at);
            // the plane through that point, as height and slope along the two flat axes of the motion space
            motion.GroundSlopeX = up.x / up.y;
            motion.GroundSlopeY = up.z / up.y;
            motion.GroundHeight = p.z - motion.GroundSlopeX * p.x - motion.GroundSlopeY * p.y;
        }

        // Unity: y up, face along +z, left handed. Motion space: z up, face along -y, right handed, cm
        NardaMotion.V3 ToMotion(Vector3 v) { v = (v - origin) * scale; return new NardaMotion.V3(-v.x, -v.z, v.y); }
        static NardaMotion.Q4 ToMotion(Quaternion q) => new NardaMotion.Q4(q.x, q.z, -q.y, q.w);
        static Quaternion ToUnity(NardaMotion.Q4 q) => new Quaternion(q.x, -q.z, q.y, q.w);
    }
}

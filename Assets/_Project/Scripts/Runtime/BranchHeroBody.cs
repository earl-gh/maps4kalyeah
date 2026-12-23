using UnityEngine;

namespace Branch.Gameplay
{
    /// <summary>
    /// Moves the hero's body on top of the animation clips, so it answers the player at once.
    /// Running: the hips and feet turn to the way the hero travels while the chest keeps the aim, and the stride grows with the speed, so feet do not skate.
    /// Weight: the body leans into a start, a stop and a turn, and dips on landing.
    /// Dash and slide in any direction, in the manner of Call of Duty's omnimovement: the body drops, one leg reaches along the travel,
    /// the other folds under it, the chest leans against the travel and the slingshot stays on target.
    /// Runs after the animator and before the hero places the slingshot in the hand.
    /// </summary>
    [DefaultExecutionOrder(-20)]
    [DisallowMultipleComponent]
    public sealed class BranchHeroBody : MonoBehaviour
    {
        public DeadlockHeroController hero;
        public DeadlockCameraRig rig;

        [Header("Feet")]
        [Tooltip("Metres a second that the feet cover in the forward and backward run clips at normal speed.")] public float clipForward = 1.6f, clipBack = 2.0f;
        [Tooltip("The run clip never plays faster than this, or the legs look like a cartoon.")] public float fastestPlay = 2.2f;
        [Tooltip("The stride never grows longer than this.")] public float longestStride = 1.85f;
        [Range(0f, 1f), Tooltip("Share of the turn that the hips take. The feet take all of it.")] public float hipShare = 0.62f;

        [Header("Weight")]
        public float leanPerAcceleration = 0.42f;
        public float mostLean = 11f;
        public float runLean = 5f;
        public float crouchDrop = 0.17f;
        [Range(0f, 1f), Tooltip("Share of the camera's up and down look that the back follows.")] public float aimShare = 0.55f;

        [Header("Dash and slide")]
        public float poseIn = 0.07f, poseOut = 0.18f;

        private Transform _pelvis, _head;
        private Transform[] _spine;
        private readonly Leg _left = new Leg(), _right = new Leg();
        private Animator _animator;
        private float _travel, _moving, _play = 1f, _stride = 1f, _crouch, _air, _dip, _dipSpeed, _dash, _slide, _dashTurn;
        private bool _back, _leadRight, _wasGrounded = true;
        private Vector3 _lean, _leanSpeed, _lastVelocity, _dashWay = Vector3.forward;
        private float _fall;

        private sealed class Leg
        {
            public Transform thigh, calf, foot;
            public Vector3 at;       // foot, in hero space, as the clip has it
            public Quaternion turn;  // foot rotation, in hero space
            public Vector3 knee;     // the way the knee points, in hero space
        }

        /// <summary>How deep the hero is in the dash or slide pose, 0 to 1.</summary>
        public float Pose => Mathf.Max(_dash, _slide);

        /// <summary>For checks: where the leading foot is, in hero space.</summary>
        public Vector3 LeadFoot => transform.InverseTransformPoint((_leadRight ? _right : _left).foot.position);

        /// <summary>What the run blend tree gets: forward or backward only. Side steps are made by turning the hips.</summary>
        public float RunForward { get; private set; }

        private void Start() => Bind();

        private void Bind()
        {
            _animator = GetComponentInChildren<Animator>();
            if (_animator == null)
                return;
            // Out of the camera's sight the animator would stop writing the bones, and this script would add its pose to its own old pose.
            _animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            Transform root = _animator.transform;
            _pelvis = Find(root, "pelvis");
            _head = Find(root, "head");
            _spine = new[] { Find(root, "spine_01"), Find(root, "spine_02"), Find(root, "spine_03") };
            Hook(_left, root, "_l");
            Hook(_right, root, "_r");
            if (_pelvis == null || _head == null || _spine[0] == null || _spine[1] == null || _spine[2] == null || _left.foot == null || _right.foot == null)
            {
                Debug.LogWarning("[BranchHeroBody] The hero's bones cannot be reached, so only the clips move the body.");
                enabled = false;
            }
        }

        private static void Hook(Leg leg, Transform root, string side)
        {
            leg.thigh = Find(root, "thigh" + side);
            leg.calf = Find(root, "calf" + side);
            leg.foot = Find(root, "foot" + side);
        }

        public static Transform Find(Transform root, string name)
        {
            if (root.name == name)
                return root;
            foreach (Transform child in root)
            {
                Transform hit = Find(child, name);
                if (hit != null)
                    return hit;
            }
            return null;
        }

        /// <summary>The hero calls this once a frame, before the animator runs.</summary>
        public void Drive(float dt)
        {
            Vector3 v = hero.transform.InverseTransformDirection(hero.Velocity);
            v.y = 0f;
            float speed = v.magnitude;
            _moving = Mathf.MoveTowards(_moving, speed > 0.35f && hero.IsGrounded ? 1f : 0f, dt / 0.10f);
            if (speed > 0.35f)
            {
                float way = Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg;
                _back = Mathf.Abs(way) > (_back ? 82f : 98f);
                float turn = _back ? Mathf.DeltaAngle(180f, way) : way;
                // From one side to the other the hips swing through the front, never through the back.
                _travel = Mathf.Lerp(_travel, turn, 1f - Mathf.Exp(-15f * dt));
            }
            float clip = _back ? clipBack : clipForward;
            float wanted = speed / clip * 1.15f; // the leg cannot reach the ends of a long stride, so it asks for a little more
            float play = Mathf.Clamp(Mathf.Sqrt(wanted) * 1.12f, 1f, fastestPlay);
            float stride = Mathf.Clamp(wanted / play, 0.55f, longestStride);
            float ease = 1f - Mathf.Exp(-14f * dt);
            _play = Mathf.Lerp(_play, speed > 0.35f ? play : 1f, ease);
            // In the backward clip the feet still step as in a forward run, so there the stride is turned round.
            _stride = Mathf.Lerp(_stride, _back ? -stride : stride, ease);
            float forward = speed > 0.35f && Pose < 0.5f ? (_back ? -1f : 1f) : 0f;
            RunForward = Mathf.MoveTowards(RunForward, forward, dt / 0.09f);
            if (_animator != null)
                _animator.speed = Mathf.Lerp(1f, _play, _moving);

            // The spring that carries the weight of the body.
            Vector3 push = (hero.Velocity - _lastVelocity) / Mathf.Max(dt, 1e-4f);
            _lastVelocity = hero.Velocity;
            push = hero.transform.InverseTransformDirection(new Vector3(push.x, 0f, push.z));
            bool busy = hero.IsSignatureDashing || hero.IsSliding || !hero.IsGrounded;
            Vector3 aim = busy ? Vector3.zero : Vector3.ClampMagnitude(push * leanPerAcceleration, mostLean) + v / 5.2f * runLean;
            _lean = Vector3.SmoothDamp(_lean, aim, ref _leanSpeed, 0.085f, 1000f, dt);

            if (!hero.IsGrounded)
                _fall = Mathf.Min(_fall, hero.Velocity.y);
            if (hero.IsGrounded && !_wasGrounded)
                _dipSpeed += Mathf.Clamp(-_fall, 0f, 9f) * 0.16f;
            if (hero.IsGrounded)
                _fall = 0f;
            _wasGrounded = hero.IsGrounded;
            _dipSpeed += (-_dip * 210f - _dipSpeed * 22f) * dt;
            _dip = Mathf.Clamp(_dip + _dipSpeed * dt, -0.03f, 0.13f);
            _air = Mathf.MoveTowards(_air, hero.IsGrounded ? 0f : 1f, dt / 0.08f);
            _crouch = Mathf.MoveTowards(_crouch, hero.IsCrouching && !hero.IsSliding ? 1f : 0f, dt / 0.14f);

            bool dash = hero.IsSignatureDashing, slide = hero.IsSliding;
            if ((dash || slide) && speed > 0.5f)
            {
                if (Pose < 0.05f)
                {
                    // The right leg leads to the right, the left leg everywhere else: the slingshot hand stays free.
                    _leadRight = v.x > 0.35f * speed;
                    _dashWay = v / speed;
                }
                _dashWay = Vector3.Slerp(_dashWay, v / speed, 1f - Mathf.Exp(-18f * dt)).normalized;
                float way = Mathf.Atan2(_dashWay.x, _dashWay.z) * Mathf.Rad2Deg;
                _dashTurn = Mathf.Abs(way) > 100f ? Mathf.DeltaAngle(180f, way) : way;
            }
            _dash = Mathf.MoveTowards(_dash, dash ? 1f : 0f, dt / (dash ? poseIn : poseOut));
            _slide = Mathf.MoveTowards(_slide, slide ? 1f : 0f, dt / (slide ? poseIn * 1.3f : poseOut));
        }

        private void LateUpdate()
        {
            if (_pelvis == null)
                return;
            Transform h = transform;
            Quaternion toWorld = h.rotation, toHero = Quaternion.Inverse(toWorld);
            Read(_left, h, toHero);
            Read(_right, h, toHero);

            float pose = BranchCameraFraming.Ease(Pose);
            float slide = Pose > 0.001f ? _slide / (_slide + _dash) : 0f;
            float run = _moving * (1f - _air) * (1f - pose);
            float turn = _travel * run;
            Quaternion feet = Quaternion.Euler(0f, turn, 0f);
            float hips = Mathf.Lerp(turn * hipShare, _dashTurn * 0.6f, pose);

            // 1. Where the feet go.
            Vector3 along = feet * Vector3.forward;
            foreach (Leg leg in new LegPair(_left, _right))
            {
                Vector3 at = feet * leg.at;
                float ahead = Vector3.Dot(at, along);
                at += along * (ahead * (Mathf.Lerp(1f, _stride, run) - 1f));
                leg.turn = feet * leg.turn;
                if (pose > 0f)
                {
                    bool lead = leg == _right == _leadRight;
                    Vector3 side = new Vector3(leg == _right ? 0.09f : -0.09f, 0f, 0f);
                    Vector3 reach = lead
                        ? _dashWay * Mathf.Lerp(0.40f, 0.47f, slide) + side * 0.6f + Vector3.up * Mathf.Lerp(0.10f, 0.09f, slide)
                        : _dashWay * Mathf.Lerp(-0.26f, -0.07f, slide) + side * 1.5f + Vector3.up * Mathf.Lerp(0.13f, 0.11f, slide);
                    at = Vector3.Lerp(at, reach, pose);
                    Quaternion point = Quaternion.AngleAxis(lead ? -24f : 38f, Vector3.Cross(Vector3.up, _dashWay)) * Quaternion.Euler(0f, _dashTurn * 0.8f, 0f);
                    leg.turn = Quaternion.Slerp(leg.turn, point * Quaternion.Inverse(feet) * leg.turn, pose);
                }
                leg.at = at;
            }

            // 2. The hips: lower, turned to the travel, leaning.
            float drop = _crouch * crouchDrop * (1f - pose) + _dip + pose * Mathf.Lerp(0.19f, 0.29f, slide) + run * Mathf.Max(0f, Mathf.Abs(_stride) - 1f) * 0.05f;
            Vector3 shift = new Vector3(_lean.x, 0f, _lean.z) * 0.0035f - _dashWay * (0.05f * pose);
            _pelvis.position += toWorld * (shift - Vector3.up * drop);
            Quaternion lean = Quaternion.Euler(_lean.z, 0f, -_lean.x);
            Quaternion back = Quaternion.AngleAxis(-Mathf.Lerp(13f, 22f, slide) * pose, Vector3.Cross(Vector3.up, _dashWay)); // the chest hangs behind the travel
            Turn(_pelvis, toWorld, toHero, lean * back * Quaternion.Euler(0f, hips, 0f));

            // 3. The back turns the chest to the aim again and follows the look up and down.
            float look = rig != null ? Mathf.DeltaAngle(0f, rig.Pitch) * aimShare : 0f;
            look += 9f * _crouch * (1f - pose);
            Quaternion part = Quaternion.Euler(0f, -hips / 3f, 0f), bend = Quaternion.Euler(look / 3f, 0f, 0f);
            Quaternion straighten = Quaternion.Slerp(Quaternion.identity, Quaternion.Inverse(back), 0.55f / 3f);
            foreach (Transform s in _spine)
                Turn(s, toWorld, toHero, straighten * bend * part);
            // The head stays level while the body leans.
            Turn(_head, toWorld, toHero, Quaternion.Slerp(Quaternion.identity, Quaternion.Inverse(lean), 0.7f));

            // 4. The legs reach the feet.
            Quaternion kneeTurn = Quaternion.Euler(0f, Mathf.Lerp(turn * 0.8f, _dashTurn * 0.85f, pose), 0f);
            foreach (Leg leg in new LegPair(_left, _right))
            {
                Vector3 knee = Vector3.Lerp(leg.knee.normalized, new Vector3(leg == _right ? 0.22f : -0.22f, 0.25f, 1f), pose);
                knee = kneeTurn * knee;
                Reach(leg, h.TransformPoint(leg.at), toWorld * knee, toWorld * leg.turn);
            }
        }

        private static void Read(Leg leg, Transform h, Quaternion toHero)
        {
            leg.at = h.InverseTransformPoint(leg.foot.position);
            leg.turn = toHero * leg.foot.rotation;
            leg.knee = toHero * (leg.calf.position - (leg.thigh.position + leg.foot.position) * 0.5f) + Vector3.forward * 0.03f;
        }

        /// <summary>Turns a bone by a rotation given in hero space.</summary>
        private static void Turn(Transform bone, Quaternion toWorld, Quaternion toHero, Quaternion by) => bone.rotation = toWorld * by * toHero * bone.rotation;

        /// <summary>Bends the leg so that the foot stands on its spot, with the knee on the side of the hint.</summary>
        private static void Reach(Leg leg, Vector3 target, Vector3 hint, Quaternion foot)
        {
            Vector3 hip = leg.thigh.position;
            float a = Vector3.Distance(hip, leg.calf.position), b = Vector3.Distance(leg.calf.position, leg.foot.position);
            Vector3 to = target - hip;
            float d = Mathf.Clamp(to.magnitude, Mathf.Abs(a - b) + 0.01f, (a + b) * 0.995f);
            Vector3 way = to.normalized;
            float across = Mathf.Clamp((a * a + d * d - b * b) / (2f * a * d), -1f, 1f);
            Vector3 bend = Vector3.ProjectOnPlane(hint, way);
            bend = bend.sqrMagnitude > 1e-6f ? bend.normalized : Vector3.ProjectOnPlane(leg.calf.position - hip, way).normalized;
            Vector3 knee = hip + way * (a * across) + bend * (a * Mathf.Sqrt(1f - across * across));
            leg.thigh.rotation = Quaternion.FromToRotation(leg.calf.position - hip, knee - hip) * leg.thigh.rotation;
            leg.calf.rotation = Quaternion.FromToRotation(leg.foot.position - leg.calf.position, hip + way * d - leg.calf.position) * leg.calf.rotation;
            leg.foot.rotation = foot;
        }

        /// <summary>Two legs without a new array every frame.</summary>
        private struct LegPair
        {
            private readonly Leg _a, _b;
            private int _i;

            public LegPair(Leg a, Leg b)
            {
                _a = a;
                _b = b;
                _i = 0;
                Current = null;
            }

            public Leg Current { get; private set; }
            public LegPair GetEnumerator() => this;

            public bool MoveNext()
            {
                Current = _i == 0 ? _a : _b;
                return _i++ < 2;
            }
        }
    }
}

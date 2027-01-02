using UnityEngine;

namespace Kalyeah.Mvp
{
    public enum SlingPhase { Down, Raise, Drawn, After, Reload }

    /// <summary>The slingshot of one player: pouch, draw, release and reload. Knows nothing of the scene, so bots, player and tests use the same one.</summary>
    public sealed class Sling
    {
        public const int Pouch = 7, BodyDamage = 25, HeadDamage = 50;
        public const float RaiseTime = 0.22f, CycleTime = 0.90f, AfterTime = 0.18f, RelaxTime = 2f, ReloadTime = 3f;
        public const float StoneSpeed = 48f, StoneDrop = 3f, LongRange = 25f, LongShare = 0.75f, Reach = 90f;
        public const float BodyRadius = 0.23f, HeadRadius = 0.18f;

        public int Ammo = Pouch;
        public SlingPhase Phase;
        /// <summary>Seconds in this phase.</summary>
        public float T;
        float m_Asked, m_Idle;

        public void Reset() { Ammo = Pouch; Phase = SlingPhase.Down; T = m_Asked = m_Idle = 0; }

        void Go(SlingPhase p) { Phase = p; T = 0; m_Idle = 0; }

        public void Reload()
        {
            if (Ammo < Pouch && Phase != SlingPhase.Reload) Go(SlingPhase.Reload);
        }

        /// <summary>Returns true at the moment a stone leaves. Held fire shoots again and again; aim keeps the band drawn.</summary>
        public bool Tick(float dt, bool fire, bool aim, bool free)
        {
            T += dt;
            m_Asked = fire ? 0.25f : m_Asked - dt; // a tap just before the band is ready still counts
            if (!free)
            {
                if (Phase != SlingPhase.Down) Go(SlingPhase.Down); // both hands are busy; a broken reload starts over
                return false;
            }
            bool want = m_Asked > 0;
            switch (Phase)
            {
                case SlingPhase.Down:
                    if (Ammo == 0) Go(SlingPhase.Reload);
                    else if (want || aim) Go(SlingPhase.Raise);
                    break;
                case SlingPhase.Raise:
                    if (want) m_Asked = 0.25f;
                    if (T >= RaiseTime) Go(SlingPhase.Drawn);
                    break;
                case SlingPhase.Drawn:
                    if (want)
                    {
                        Ammo--;
                        m_Asked = 0;
                        Go(SlingPhase.After);
                        return true;
                    }
                    m_Idle = aim ? 0 : m_Idle + dt;
                    if (m_Idle > RelaxTime) Go(SlingPhase.Down);
                    break;
                case SlingPhase.After:
                    if (Ammo == 0 && T >= AfterTime) Go(SlingPhase.Reload);
                    else if (T >= CycleTime) Go(SlingPhase.Drawn);
                    break;
                case SlingPhase.Reload:
                    if (T >= ReloadTime) { Ammo = Pouch; Go(SlingPhase.Down); }
                    break;
            }
            return false;
        }

        /// <summary>Where a stone that flies from a to b meets a hero: 0 nothing, 1 body, 2 head. share tells how far along the way.</summary>
        public static int Meets(Vector3 a, Vector3 b, Vector3 feet, Vector3 head, out float share)
        {
            int part = 0;
            share = 2f;
            Vector3 low = feet + Vector3.up * BodyRadius, high = head + Vector3.down * 0.30f;
            if (high.y < low.y) high.y = low.y;
            for (int i = 0; i <= 4; i++) // five balls from the feet to the shoulders
                if (Ball(a, b, Vector3.Lerp(low, high, i / 4f), BodyRadius, ref share)) part = 1;
            if (Ball(a, b, head, HeadRadius, ref share)) part = 2;
            return part;
        }

        static bool Ball(Vector3 a, Vector3 b, Vector3 c, float r, ref float share)
        {
            Vector3 d = b - a, m = a - c;
            float aa = Vector3.Dot(d, d), bb = Vector3.Dot(m, d), cc = Vector3.Dot(m, m) - r * r, q = bb * bb - aa * cc;
            if (aa < 1e-9f || q < 0) return false;
            float t = cc < 0 ? 0 : (-bb - Mathf.Sqrt(q)) / aa;
            if (t < 0 || t > 1 || t >= share) return false;
            share = t;
            return true;
        }

        public static int Damage(int part, float metres) =>
            Mathf.RoundToInt((part == 2 ? HeadDamage : BodyDamage) * (metres > LongRange ? LongShare : 1f));
    }
}

using System;
using System.Collections.Generic;
using UnityEngine;

namespace Kalyeah.Mvp
{
    /// <summary>What a hero does and wants. The scene fills the first part, a bot or the player the second.</summary>
    public sealed class FighterState
    {
        public int Id;
        public Vector3 Pos, Vel, Head;
        public float Yaw, Pitch;
        public bool Crouching, Human;
        public readonly Sling Sling = new Sling();

        public Vector3 Move; // on the ground, length 1 is a full run
        public float WantYaw, WantPitch, Spread;
        public Vector3? AimAt; // the point under the crosshair of a human
        public bool Fire, Aim, Crouch, Jump, Slide, Work;
    }

    public interface IArena
    {
        KalyeahMatch Match { get; }
        NavMap Nav { get; }
        FighterState[] Fighters { get; }
        Vector3 SplitterPos { get; }
        /// <summary>Is there nothing but air between the eyes of one and the body of the other?</summary>
        bool Sees(int a, int b);
        float Random { get; }
    }

    /// <summary>Plays every hero that is not a human. One plan for each team, one head for each bot.</summary>
    public sealed class Bots
    {
        sealed class Mind
        {
            public readonly List<int> Path = new List<int>();
            public int Step, Node, Goal = -1, Foe = -1, Job, Hold = -1, LookAt = -1, Before = -1, To = -1; // Job: site 0 or 1, 2 middle, 3 on the way back, 4 away from the team
            public float Pause, Think, Next, React, Seen, Stuck, LookTime, Strafe, StrafeTime, Bad, Away;
            public Vector3 LastSeen, StuckAt, Move;
            public Vector2 Miss, MissAim;
            public bool Arrived => Step >= Path.Count;
        }

        // How good they are. Reaction in seconds, aim error in degrees, turn speed in degrees a second.
        const float ReactLow = 0.35f, ReactHigh = 0.75f, Error = 2.0f, TurnSpeed = 320f, ViewAngle = 60f, HearRange = 9f, CallRange = 13f;

        readonly IArena m_A;
        readonly Mind[] m_M = new Mind[10];
        readonly bool[,] m_See = new bool[10, 10];
        readonly List<int> m_Pick = new List<int>(), m_Send = new List<int>();
        int m_Site, m_Plant, m_Called = -1, m_Order;
        bool m_Went, m_Turned, m_Gathered, m_WasPlanted;
        float m_Clock, m_GoAt, m_WentAt, m_CalledAt;
        readonly float[] m_SpottedAt = new float[10];
        readonly int[] m_SpottedSite = new int[10];

        KalyeahMatch Match => m_A.Match;
        NavMap Nav => m_A.Nav;
        FighterState F(int i) => m_A.Fighters[i];

        public Bots(IArena arena)
        {
            m_A = arena;
            for (int i = 0; i < 10; i++) m_M[i] = new Mind();
        }

        float Rnd(float a, float b) => a + (b - a) * m_A.Random;
        int Rnd(int n) => Mathf.Min(n - 1, (int)(m_A.Random * n));
        bool Alive(int i) => Match.Players[i].Alive;
        bool Breaks(int i) => Match.IsBreaker(i);

        // ---- the plan of a round

        public void StartRound()
        {
            m_Clock = 0;
            m_Site = Rnd(2);
            m_Went = m_Turned = m_Gathered = m_WasPlanted = false;
            m_Called = -1;
            m_CalledAt = 0;
            float pace = m_A.Random;
            m_GoAt = pace < .3f ? 14 : pace < .75f ? Rnd(20, 28) : Rnd(32, 48);
            m_Plant = Nav.Sites[m_Site].Plants[Rnd(3)];
            for (int i = 0; i < 10; i++)
            {
                m_SpottedAt[i] = -99;
                Mind m = m_M[i];
                m.Path.Clear();
                m.Step = 0;
                m.Goal = m.Foe = m.Hold = m.LookAt = -1;
                m.Pause = m.Next = m.Stuck = m.Seen = m.LookTime = m.Bad = m.Away = 0;
                m.Seen = -99;
                m.Think = Rnd(0, .3f);
                m.Move = Vector3.zero;
                m.Node = -1;
            }
        }

        /// <summary>Armor for the round: the full one when it can be paid, the light one when the money will not do for more.</summary>
        public void Buy()
        {
            for (int i = 0; i < 10; i++)
            {
                MatchPlayer p = Match.Players[i];
                if (F(i).Human) continue;
                if (p.Armor < KalyeahMatch.FullArmor && p.Tansan >= KalyeahMatch.FullPrice) Match.TapArmor(i, true);
                else if (p.Armor < KalyeahMatch.LiteArmor && p.Tansan >= KalyeahMatch.LitePrice && (Match.Overtime || m_A.Random < .6f)) Match.TapArmor(i, false);
            }
        }

        /// <summary>The Buy Phase is over: Breakers take their ways in, Keepers their places.</summary>
        public void Open()
        {
            int first = Match.Breakers * 5, other = first == 0 ? 5 : 0;
            for (int i = 0; i < 10; i++) m_M[i].Node = Nav.Nearest(F(i).Pos);
            // one to four ways into the site; now and then one plays alone on the other side
            NavMap.Way[] ways = Nav.Sites[m_Site].Ways;
            int many = 1 + Rnd(ways.Length), shift = Rnd(ways.Length), lone = m_A.Random < .35f ? first + Rnd(5) : -1;
            for (int i = first; i < first + 5; i++)
            {
                Mind m = m_M[i];
                bool away = i == lone && i != Match.Carrier;
                m.Job = away ? 4 : m_Site;
                NavMap.Way[] w = away ? Nav.Sites[1 - m_Site].Ways : ways;
                NavMap.Way best = null;
                float most = -1;
                for (int k = 0; k < (away ? w.Length : many); k++)
                {
                    NavMap.Way c = w[(k + shift) % w.Length];
                    float like = c.Like * m_A.Random;
                    if (like > most) { most = like; best = c; }
                }
                m.Path.Clear();
                m.Step = 0;
                int here = m.Node;
                foreach (int stop in best.Stops) { Nav.Path(here, stop, m.Path); here = stop; }
                int cut = Mathf.Min(m.Path.Count, 3 + Rnd(4)); // short of the door, and wait there for each other
                m.Path.RemoveRange(m.Path.Count - cut, cut);
                m.Goal = m.Path.Count > 0 ? m.Path[m.Path.Count - 1] : here;
                m.Pause = Rnd(0, 1f);
            }
            // Keepers: two and two and one in the middle, or one of the other ways to stand
            float s = m_A.Random;
            int[] set = s < .45f ? new[] { 2, 2, 1 } : s < .6f ? new[] { 2, 1, 2 } : s < .75f ? new[] { 1, 2, 2 } : s < .88f ? new[] { 3, 1, 1 } : new[] { 1, 3, 1 };
            for (int i = other; i < other + 5; i++) { m_M[i].Hold = -1; m_M[i].Job = -1; }
            for (int site = 0; site < 3; site++)
                for (int k = 0; k < set[site]; k++)
                {
                    int hold = FreeHold(site, other);
                    int who = -1;
                    float least = float.PositiveInfinity;
                    Nav.Flood(hold);
                    for (int i = other; i < other + 5; i++)
                        if (m_M[i].Job < 0 && Nav.Far[m_M[i].Node] < least) { least = Nav.Far[m_M[i].Node]; who = i; }
                    if (who < 0) continue;
                    m_M[who].Job = site;
                    m_M[who].Hold = hold;
                    Go(who, hold, Rnd(0, .8f));
                    m_M[who].Next = Rnd(16, 32);
                }
        }

        int FreeHold(int site, int first)
        {
            int[] h = Nav.Holds[site];
            int shift = Rnd(h.Length);
            for (int k = 0; k < h.Length; k++)
            {
                int c = h[(k + shift) % h.Length];
                bool taken = false;
                for (int i = first; i < first + 5; i++) taken |= Alive(i) && m_M[i].Hold == c;
                if (!taken) return c;
            }
            return h[shift];
        }

        void Go(int i, int to, float pause = 0)
        {
            Mind m = m_M[i];
            if (F(i).Human || m.Node < 0) return;
            m.Path.Clear();
            m.Step = 0;
            Nav.Path(m.Node, to, m.Path);
            m.Goal = to;
            m.Pause = Mathf.Max(m.Pause, pause);
            m.LookAt = -1;
        }

        /// <summary>A place that watches another from 4 to 15 metres, one of the nearest to this bot.</summary>
        int Post(int i, int watch, float wide)
        {
            Nav.Flood(m_M[i].Node);
            m_Pick.Clear();
            float near = float.PositiveInfinity;
            for (int pass = 0; pass < 2; pass++)
                for (int k = 0; k < Nav.Count; k++)
                {
                    float d = (Nav.At[k] - Nav.At[watch]).sqrMagnitude;
                    if (d < 16 || d > 225 || !Nav.Sees(k, watch)) continue;
                    if (pass == 0) near = Mathf.Min(near, Nav.Far[k]);
                    else if (Nav.Far[k] < near + wide) m_Pick.Add(k);
                }
            return m_Pick.Count > 0 ? m_Pick[Rnd(m_Pick.Count)] : watch;
        }

        int Near(int i, int[] places)
        {
            Nav.Flood(m_M[i].Node);
            int best = places[0];
            foreach (int p in places) if (Nav.Far[p] + Rnd(0, 6) < Nav.Far[best]) best = p;
            return best;
        }

        // ---- every frame

        public void Tick(float dt)
        {
            if (Match.Phase == MatchPhase.Over) return;
            bool live = Match.CanAct;
            if (live)
            {
                m_Clock += dt;
                // two lines of sight a frame are enough: 25 pairs are all new after a fifth of a second
                for (int k = 0; k < 2; k++) Look(m_Order++ % 25);
            }
            else Array.Clear(m_See, 0, 100);
            for (int i = 0; i < 10; i++)
            {
                FighterState f = F(i);
                if (!Alive(i)) { m_M[i].Foe = -1; continue; }
                int node = Nav.Nearest(f.Pos);
                if (node >= 0) m_M[i].Node = node;
            }
            if (live)
            {
                Breakers(dt);
                Keepers(dt);
            }
            for (int i = 0; i < 10; i++)
                if (Alive(i) && !F(i).Human)
                    Act(i, dt, live);
        }

        void Look(int pair)
        {
            int a = pair / 5, b = 5 + pair % 5;
            if (!Alive(a) || !Alive(b)) { m_See[a, b] = m_See[b, a] = false; return; }
            bool open = (F(a).Pos - F(b).Pos).sqrMagnitude < 4900 && m_A.Sees(a, b);
            Notice(a, b, open);
            Notice(b, a, open);
        }

        void Notice(int i, int j, bool open)
        {
            FighterState f = F(i), g = F(j);
            Vector3 d = g.Pos - f.Pos;
            bool see = open && (m_See[i, j] || d.sqrMagnitude < 9 || Mathf.Abs(Turn(YawOf(d) - f.Yaw)) < (f.Vel.sqrMagnitude > 9 ? ViewAngle * .7f : ViewAngle));
            bool hear = !see && !Breaks(i) && g.Vel.sqrMagnitude > 20 && d.sqrMagnitude < CallRange * CallRange && g.Pos.z > -12;
            if (see || hear)
            {
                m_SpottedAt[j] = m_Clock;
                m_SpottedSite[j] = g.Pos.z < -12 ? 2 : g.Pos.x < -11 ? 0 : g.Pos.x > 12.5f ? 1 : 2;
            }
            if (!see && g.Vel.sqrMagnitude > 20 && d.sqrMagnitude < HearRange * HearRange && m_M[i].Foe < 0)
            {
                m_M[i].LastSeen = g.Pos; // running steps close by: turn to them
                m_M[i].Seen = m_Clock - 1;
            }
            m_See[i, j] = see;
        }

        /// <summary>Somebody was hit: look where the stone came from.</summary>
        public void Hurt(int i, int by)
        {
            if (by < 0) return;
            m_M[i].LastSeen = F(by).Pos;
            m_M[i].Seen = m_Clock;
        }

        bool Threat(int i)
        {
            int o = i < 5 ? 5 : 0;
            for (int j = o; j < o + 5; j++) if (m_See[i, j] && Alive(j)) return true;
            return false;
        }

        void Breakers(float dt)
        {
            int first = Match.Breakers * 5, carrier = Match.Carrier, alive = Match.AliveIn(Match.Breakers);
            if (alive == 0) return;
            if (Match.Splitter == SplitterState.Ground)
            {
                int at = Nav.Nearest(m_A.SplitterPos), who = -1;
                if (at < 0) return;
                Nav.Flood(at);
                for (int i = first; i < first + 5; i++)
                    if (Alive(i) && !F(i).Human && m_M[i].Node >= 0 && (who < 0 || Nav.Far[m_M[i].Node] < Nav.Far[m_M[who].Node])) who = i;
                if (who >= 0 && m_M[who].Goal != at) { m_M[who].Pause = 0; Go(who, at); m_M[who].Job = m_Site; }
                return;
            }
            if (Match.Phase == MatchPhase.Planted)
            {
                int plant = Nav.Nearest(m_A.SplitterPos);
                for (int i = first; i < first + 5; i++)
                {
                    Mind m = m_M[i];
                    if (!Alive(i) || F(i).Human || plant < 0) continue;
                    if (!m_WasPlanted || m_Clock > m.Next && m.Foe < 0)
                    {
                        Go(i, Post(i, plant, m_WasPlanted ? 6 : 12), Rnd(0, .8f));
                        m.Next = m_Clock + Rnd(5, 12);
                    }
                }
                m_WasPlanted = true;
                return;
            }
            // a human carrier decides the site by going there
            if (carrier >= 0 && F(carrier).Human)
                for (int s = 0; s < 2; s++)
                    if (s != m_Site && (F(carrier).Pos - Nav.At[Nav.Sites[s].Plants[0]]).magnitude < 20 && (F(carrier).Pos - Nav.At[Nav.Sites[1 - s].Plants[0]]).magnitude > 30)
                    {
                        m_Site = s;
                        m_Plant = Nav.Sites[s].Plants[Rnd(3)];
                        m_Went = false;
                        m_GoAt = m_Clock;
                    }
            if (!m_Went)
            {
                bool ready = true;
                for (int i = first; i < first + 5; i++) ready &= !Alive(i) || F(i).Human || m_M[i].Job == 4 || m_M[i].Arrived;
                if (ready && m_Clock > m_GoAt * .6f || m_Clock > m_GoAt + 8 || Match.TimeLeft < 42)
                {
                    m_Went = true;
                    m_WentAt = m_Clock;
                    for (int i = first; i < first + 5; i++)
                        if (Alive(i) && m_M[i].Job != 4) { m_M[i].Job = m_Site; Go(i, i == carrier ? m_Plant : Post(i, m_Plant, 9), i == carrier ? Rnd(2f, 4f) : Rnd(0, 3f)); }
                }
            }
            else if (!m_Turned && Match.TimeLeft > 45 && Match.Worker < 0 && alive <= 2 && Match.AliveIn(1 - Match.Breakers) > alive && m_A.Random < dt * .5f)
            {
                m_Turned = true; // held too well: try the other bridge
                m_Went = false;
                m_Site = 1 - m_Site;
                m_Plant = Nav.Sites[m_Site].Plants[Rnd(3)];
                m_GoAt = m_Clock + 14;
                for (int i = first; i < first + 5; i++)
                    if (Alive(i)) { m_M[i].Job = m_Site; Go(i, Near(i, Nav.Sites[m_Site].Ways[Rnd(2)].Stops)); }
            }
            for (int i = first; i < first + 5; i++)
            {
                Mind m = m_M[i];
                if (!Alive(i) || F(i).Human || !m.Arrived || m.Foe >= 0) continue;
                if (m.Job == 4 && (m_Went && m_Clock > m_WentAt + 3 || Match.TimeLeft < 38)) { m.Job = m_Site; Go(i, Post(i, m_Plant, 9)); }
                else if (m_Went && i == carrier && m.Node != m_Plant && (F(i).Pos - Nav.At[m_Plant]).sqrMagnitude > 1) Go(i, m_Plant);
                else if (m_Went && i != carrier && m.Job == m_Site && m_Clock > m.Next) { Go(i, Post(i, m_Plant, 6)); m.Next = m_Clock + Rnd(4, 9); }
            }
        }

        void Keepers(float dt)
        {
            int team = 1 - Match.Breakers, first = team * 5;
            if (Match.AliveIn(team) == 0) return;
            bool planted = Match.Phase == MatchPhase.Planted;
            int want = -1, many = 0;
            if (planted) { want = Nav.SiteAt(m_A.SplitterPos); many = 5; }
            else
            {
                int a = 0, b = 0;
                for (int j = Match.Breakers * 5, k = 0; k < 5; k++, j++)
                    if (Alive(j) && m_Clock - m_SpottedAt[j] < 6) { if (m_SpottedSite[j] == 0) a++; else if (m_SpottedSite[j] == 1) b++; }
                want = a > b ? 0 : b > a ? 1 : -1;
                many = Mathf.Max(a, b);
            }
            if (want >= 0 && m_Clock > m_CalledAt)
            {
                // the call: as many come over as are needed, the nearest first
                m_CalledAt = m_Clock + (planted ? .2f : .8f);
                if (want != m_Called) m_Gathered = false;
                m_Called = want;
                int need = Mathf.Min(many >= 3 ? 5 : many + 1, Match.AliveIn(team)), have = 0;
                for (int i = first; i < first + 5; i++) if (Alive(i) && m_M[i].Job >= 0 && (m_M[i].Job == want || m_M[i].Job >= 3 && m_M[i].To == want)) have++;
                if (have < Mathf.Max(need, many))
                {
                    Nav.Flood(Nav.Sites[want].Gates[0]);
                    for (; have < Mathf.Max(need, many); have++)
                    {
                        int who = -1;
                        for (int i = first; i < first + 5; i++)
                            if (Alive(i) && !F(i).Human && m_M[i].Job != want && !(m_M[i].Job >= 3 && m_M[i].To == want) && (who < 0 || Nav.Far[m_M[i].Node] < Nav.Far[m_M[who].Node])) who = i;
                        if (who < 0) break;
                        m_M[who].Job = 3;
                        m_M[who].To = want;
                        m_M[who].Hold = -1;
                        m_Send.Add(who);
                    }
                    foreach (int i in m_Send) Go(i, Near(i, Nav.Sites[want].Gates), Rnd(.2f, .8f));
                    m_Send.Clear();
                }
            }
            if (planted)
            {
                int plant = Nav.Nearest(m_A.SplitterPos), puller = -1;
                if (plant < 0) return;
                bool ready = true, quiet = true;
                for (int i = first; i < first + 5; i++)
                {
                    if (!Alive(i) || F(i).Human) continue;
                    Mind m = m_M[i];
                    if (m.Job != 3 && m.Job != 5 && !Nav.Sees(m.Node, plant)) { m.Job = 3; m.To = want; Go(i, Near(i, Nav.Sites[want].Gates)); }
                    ready &= m.Job != 3 || m.Arrived;
                    quiet &= m.Foe < 0;
                    if (m.Goal == plant) puller = i;
                }
                if (!m_Gathered && (ready || Match.TimeLeft < 27))
                {
                    m_Gathered = true;
                    for (int i = first; i < first + 5; i++)
                        if (Alive(i)) { m_M[i].Job = 5; Go(i, Post(i, plant, 6), Rnd(0, .6f)); m_M[i].Next = m_Clock + Rnd(3, 6); }
                }
                if (m_Gathered && puller < 0 && (quiet || Match.TimeLeft < 15) && !HumanPulls(first))
                {
                    Nav.Flood(plant);
                    for (int i = first; i < first + 5; i++)
                        if (Alive(i) && !F(i).Human && (puller < 0 || Nav.Far[m_M[i].Node] < Nav.Far[m_M[puller].Node])) puller = i;
                    if (puller >= 0) { Go(puller, plant); m_M[puller].Job = 5; }
                }
                for (int i = first; i < first + 5; i++)
                {
                    Mind m = m_M[i];
                    if (Alive(i) && !F(i).Human && m.Job == 5 && i != puller && m.Arrived && m.Foe < 0 && m_Clock > m.Next) { Go(i, Post(i, plant, 4)); m.Next = m_Clock + Rnd(4, 9); }
                }
                return;
            }
            for (int i = first; i < first + 5; i++)
            {
                Mind m = m_M[i];
                if (!Alive(i) || F(i).Human || !m.Arrived || m.Foe >= 0) continue;
                if (m.Job == 3) { m.Job = m.To; m.Hold = FreeHold(m.To, first); Go(i, m.Hold, Rnd(0, .6f)); m.Next = m_Clock + Rnd(10, 20); }
                else if (m_Clock > m.Next && m.Job < 3)
                {
                    m.Next = m_Clock + Rnd(12, 26);
                    if (m_A.Random < .5f) { m.Hold = FreeHold(m.Job, first); Go(i, m.Hold); }
                }
            }
        }

        bool HumanPulls(int first)
        {
            for (int i = first; i < first + 5; i++) if (F(i).Human && Match.Worker == i) return true;
            return false;
        }

        // ---- one bot

        void Act(int i, float dt, bool live)
        {
            FighterState f = F(i);
            Mind m = m_M[i];
            f.Fire = f.Aim = f.Crouch = f.Jump = f.Slide = f.Work = false;
            int plant = Match.Splitter == SplitterState.Planted ? Nav.Nearest(m_A.SplitterPos) : -1;

            // the nearest enemy in sight
            int foe = -1;
            float near = float.PositiveInfinity;
            for (int j = i < 5 ? 5 : 0, k = 0; k < 5; k++, j++)
                if (m_See[i, j] && Alive(j) && (F(j).Pos - f.Pos).sqrMagnitude < near) { near = (F(j).Pos - f.Pos).sqrMagnitude; foe = j; }
            if (foe != m.Foe)
            {
                if (foe >= 0) m.React = Rnd(ReactLow, ReactHigh) * (m_Clock - m.Seen < 1.5f ? .6f : 1) * .8f; // waiting or walking: quicker waiting bots win too many rounds for the Breakers after the plant
                m.Foe = foe;
            }
            if (foe >= 0) { m.LastSeen = F(foe).Pos; m.Seen = m_Clock; }
            m.Pause -= dt;
            m.StrafeTime -= dt;
            if (live) StepBack(i, f, m, foe, dt);

            // the big jobs: plant and pull
            bool onSpot = plant >= 0 && !Breaks(i) && (f.Pos - m_A.SplitterPos).sqrMagnitude < 1.7f;
            bool canPlant = live && Match.Carrier == i && m_Went && Nav.SiteAt(f.Pos) >= 0 && (f.Pos - Nav.At[m_Plant]).sqrMagnitude < 2.2f;
            if ((onSpot && m.Goal == plant || canPlant) && (foe < 0 && (m_Clock - m.Seen > 1.5f || Match.Worker == i) || Match.Worker == i && near > 300 || Match.TimeLeft < 9))
            {
                f.Work = true;
                f.Move = m.Move = Vector3.zero;
                Face(f, m, LookDir(i, m, dt), dt, 0);
                return;
            }

            // walk
            Vector3 go = Vector3.zero;
            if (m.Away > 0) go = Follow(i, f, m, dt);
            else if (foe >= 0 && m.React <= 0 && !(Match.Carrier == i && m_Went && near > 400))
            {
                // a fight: step from side to side, shoot, sometimes low
                if (m.StrafeTime <= 0)
                {
                    m.StrafeTime = Rnd(.5f, 1.3f);
                    float r = m_A.Random;
                    m.Strafe = r < .35f ? 0 : r < .67f ? 1 : -1;
                }
                Vector3 d = (F(foe).Pos - f.Pos).normalized, side = new Vector3(d.z, 0, -d.x) * m.Strafe;
                int there = m.Strafe == 0 ? -1 : Nav.Nearest(f.Pos + side * 1.2f);
                if (there >= 0 && (Nav.At[there] - f.Pos - side * 1.2f).sqrMagnitude < .6f) go = side * .62f;
                f.Crouch = m.Strafe == 0 && near > 120 && (i * 7 + (int)m.Seen) % 3 == 0;
            }
            else if (m.Pause <= 0) go = Follow(i, f, m, dt);
            m.Move = Vector3.Lerp(m.Move, go, 1 - Mathf.Exp(-10 * dt));
            f.Move = m.Move.sqrMagnitude < .01f ? Vector3.zero : m.Move;

            // look and shoot
            if (foe >= 0)
            {
                m.React -= dt;
                FighterState g = F(foe);
                float dist = Mathf.Sqrt(near);
                Vector3 eye = f.Pos + Vector3.up * 1.0f, to = Vector3.Lerp(g.Pos, g.Head, .72f) + g.Vel * (dist / Sling.StoneSpeed) - eye;
                if (m.Think <= 0)
                {
                    m.Think = Rnd(.25f, .5f);
                    float wide = Error * (1 + g.Vel.magnitude * .12f + f.Vel.magnitude * .25f) * (Mathf.Max(.55f, 9f / (dist + 4f)) + .25f);
                    m.MissAim = new Vector2(Rnd(-1, 1) + Rnd(-1, 1), (Rnd(-1, 1) + Rnd(-1, 1)) * .6f) * wide * .75f;
                }
                m.Miss = Vector2.Lerp(m.Miss, m.MissAim, 1 - Mathf.Exp(-9 * dt));
                Face(f, m, to, dt, 1);
                f.Aim = true;
                float off = Mathf.Abs(Turn(f.WantYaw - f.Yaw));
                f.Fire = m.React <= 0 && off < 4;
            }
            else Face(f, m, LookDir(i, m, dt), dt, 0);
            m.Think -= dt;
            if (foe < 0 && f.Sling.Ammo <= 3 && m_Clock - m.Seen > 1.5f) f.Sling.Reload();
        }

        /// <summary>Two against one, or nearly out: into cover, and back a moment later.</summary>
        void StepBack(int i, FighterState f, Mind m, int foe, float dt)
        {
            if (m.Away > 0)
            {
                m.Away -= dt;
                if (m.Away <= 0 && m.Before >= 0) Go(i, m.Before);
                return;
            }
            if (foe < 0 || m.Node < 0 || Match.Worker == i) return;
            int many = 0;
            for (int j = i < 5 ? 5 : 0, k = 0; k < 5; k++, j++) if (m_See[i, j]) many++;
            MatchPlayer p = Match.Players[i];
            if (m_A.Random > dt * ((many >= 2 ? 1.6f : 0) + (p.Health + p.Armor <= 50 ? .8f : 0) + (f.Sling.Phase == SlingPhase.Reload ? 1.5f : 0))) return;
            Nav.Flood(m.Node);
            int best = -1;
            for (int k = 0; k < Nav.Count; k++)
            {
                if (Nav.Far[k] > (best < 0 ? 7 : Nav.Far[best])) continue;
                bool safe = true;
                for (int j = i < 5 ? 5 : 0, n = 0; n < 5; n++, j++) safe &= !m_See[i, j] || m_M[j].Node < 0 || !Nav.Sees(k, m_M[j].Node);
                if (safe) best = k;
            }
            if (best < 0) return;
            m.Before = m.Goal >= 0 ? m.Goal : m.Node;
            m.Away = Rnd(1.6f, 3.2f);
            Go(i, best);
            m.Pause = 0;
            f.Slide = Nav.Far[best] > 2.5f && m_A.Random < .4f;
        }

        Vector3 Follow(int i, FighterState f, Mind m, float dt)
        {
            if (m.Arrived) return Vector3.zero;
            // cut corners that can be walked straight
            Vector3 to = Nav.At[m.Path[m.Step]] - f.Pos;
            to.y = 0;
            while (m.Step < m.Path.Count - 1 && (to.sqrMagnitude < .2f || to.sqrMagnitude < 2.2f && Nav.Straight(f.Pos, Nav.At[m.Path[m.Step + 1]])) || m.Step == m.Path.Count - 1 && to.sqrMagnitude < .12f)
            {
                m.Step++;
                if (m.Arrived) return Vector3.zero;
                to = Nav.At[m.Path[m.Step]] - f.Pos;
                to.y = 0;
            }
            int ahead = Mathf.Min(m.Step + 3, m.Path.Count - 1);
            if (ahead > m.Step && Nav.Straight(f.Pos, Nav.At[m.Path[ahead]])) { to = Nav.At[m.Path[ahead]] - f.Pos; to.y = 0; }
            // stuck: first a jump, then a new way
            m.Stuck += dt;
            if ((f.Pos - m.StuckAt).sqrMagnitude > .25f) { m.StuckAt = f.Pos; m.Stuck = 0; m.Bad = 0; }
            else if (m.Stuck > .7f)
            {
                m.Stuck = 0;
                f.Jump = true;
                if (++m.Bad >= 2)
                {
                    m.Bad = 0;
                    int goal = m.Goal;
                    if (m.Node >= 0) { int k = Nav.Link(m.Node, Rnd(Nav.Links(m.Node))); m.Path.Clear(); m.Step = 0; m.Path.Add(k); Nav.Path(k, goal, m.Path); }
                }
            }
            bool quiet = !Breaks(i) && m.Job < 3 && m_Clock > 22 && Match.Phase == MatchPhase.Action; // Keepers that change places do it softly
            return to.normalized * (quiet ? .55f : 1f);
        }

        /// <summary>No enemy in sight: look where one was, along the way, or at the places one can come from.</summary>
        Vector3 LookDir(int i, Mind m, float dt)
        {
            FighterState f = F(i);
            if (m_Clock - m.Seen < 2.2f) return Flat(m.LastSeen - f.Pos);
            if (!m.Arrived && m.Pause <= 0)
            {
                Vector3 p = Nav.At[m.Path[Mathf.Min(m.Step + 5, m.Path.Count - 1)]] - f.Pos;
                if (Flat(p).sqrMagnitude > 1) return Flat(p);
            }
            m.LookTime -= dt;
            if (m.LookAt < 0 || m.LookTime <= 0)
            {
                m.LookTime = Rnd(1.5f, 4f);
                if (m.Node >= 0)
                {
                    bool planted = Match.Phase == MatchPhase.Planted;
                    Vector2 s = Nav.Spawns[Breaks(i) ? 1 : 0][0];
                    Vector3 danger = planted && !Breaks(i) ? m_A.SplitterPos : new Vector3(s.x, 0, s.y);
                    bool door = !planted && !Breaks(i) && m.Job >= 0 && m.Job < 2;
                    if (door) { NavMap.Way[] w = Nav.Sites[m.Job].Ways; int[] stops = w[Rnd(w.Length)].Stops; danger = Nav.At[stops[stops.Length - 1]]; } // Keepers watch the ways in
                    float own = (Nav.At[m.Node] - danger).magnitude, best = float.PositiveInfinity;
                    for (int k = 0; k < 60; k++) // the nearest of some places in sight that lie towards the enemy
                    {
                        int c = Rnd(Nav.Count);
                        if (!Nav.Sees(m.Node, c)) continue;
                        float d = (Nav.At[c] - Nav.At[m.Node]).magnitude, towards = (Nav.At[c] - danger).magnitude - own;
                        if (d < 5) continue;
                        float score = towards + (door ? 0 : Mathf.Abs(d - 12) * .6f);
                        if (score < best) { best = score; m.LookAt = c; }
                    }
                }
            }
            return m.LookAt < 0 ? Vector3.forward : Nav.At[m.LookAt] - f.Pos;
        }

        static Vector3 Flat(Vector3 v) { v.y = 0; return v; }
        static float YawOf(Vector3 d) => Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
        static float Turn(float a) => Mathf.Repeat(a + 180, 360) - 180;

        void Face(FighterState f, Mind m, Vector3 to, float dt, float miss)
        {
            float flat = Mathf.Sqrt(to.x * to.x + to.z * to.z), rise = Sling.StoneDrop * .5f * (flat / Sling.StoneSpeed) * (flat / Sling.StoneSpeed);
            f.WantYaw = YawOf(to) + m.Miss.x * miss;
            f.WantPitch = -Mathf.Atan2(to.y + rise * miss, Mathf.Max(flat, .1f)) * Mathf.Rad2Deg + m.Miss.y * miss;
            // quick at first, soft at the end, never faster than a hand can turn
            float d = Turn(f.WantYaw - f.Yaw), step = d * (1 - Mathf.Exp(-(miss > 0 ? 12 : 6) * dt));
            f.Yaw += Mathf.Clamp(step, -TurnSpeed * dt, TurnSpeed * dt);
            f.Pitch += (Mathf.Clamp(f.WantPitch, -48, 56) - f.Pitch) * (1 - Mathf.Exp(-10 * dt));
        }
    }
}

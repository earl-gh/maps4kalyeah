using System;
using System.Collections.Generic;
using UnityEngine;

namespace Kalyeah.Mvp
{
    /// <summary>What the battle needs from the place it is played in: the real scene, or the plan of the map in a test.</summary>
    public interface IGround
    {
        /// <summary>Does a wall stop a line from a to b, and where?</summary>
        bool Blocked(Vector3 a, Vector3 b, out Vector3 at);
        /// <summary>Puts a hero down at the start of a round.</summary>
        void Place(int fighter, Vector3 at, float yaw);
    }

    /// <summary>Everything of a round that is not picture or sound: ten fighters, flying stones, the Splitter and the bots. The scene moves the heroes.</summary>
    public sealed class Battle : IArena
    {
        public struct Stone { public Vector3 At, Vel, From; public int By; public float Age; public bool Live; }

        public const float PickRange = 1.0f, PullRange = 1.4f, BoostTime = 5f, Boost = 1.3f;

        public KalyeahMatch Match { get; }
        public NavMap Nav { get; }
        public FighterState[] Fighters { get; } = new FighterState[10];
        public Vector3 SplitterPos { get; private set; }
        public readonly Stone[] Stones = new Stone[24];
        public readonly Bots Bots;

        public event Action<int> Shot;                         // who
        public event Action<int, int, int, Vector3> StoneHit;  // by, whom or -1 for a wall, part, where

        readonly IGround m_Ground;
        readonly System.Random m_Random;
        int m_Dropper = -1;

        public float Random => (float)m_Random.NextDouble();

        public Battle(IGround ground, NavMap nav, int firstBreakers, int human, int seed)
        {
            m_Ground = ground;
            Nav = nav;
            m_Random = new System.Random(seed);
            for (int i = 0; i < 10; i++) Fighters[i] = new FighterState { Id = i, Human = i == human };
            Match = new KalyeahMatch(firstBreakers);
            Bots = new Bots(this);
            Match.RoundStarted += StartRound;
            Match.PhaseChanged += () => { if (Match.Phase == MatchPhase.Action) Bots.Open(); };
        }

        /// <summary>Call once when the scene is ready. Later rounds start by themselves.</summary>
        public void StartRound()
        {
            m_Dropper = -1;
            Array.Clear(Stones, 0, Stones.Length);
            for (int side = 0; side < 2; side++)
            {
                int first = (side == 0 ? Match.Breakers : 1 - Match.Breakers) * 5, shift = m_Random.Next(5);
                for (int k = 0; k < 5; k++)
                {
                    FighterState f = Fighters[first + k];
                    Vector2 s = Nav.Spawns[side][(k + shift) % 5];
                    f.Pos = new Vector3(s.x, 0.02f, s.y);
                    f.Head = f.Pos + Vector3.up * 1.12f;
                    f.Vel = f.Move = Vector3.zero;
                    f.Yaw = f.WantYaw = side == 0 ? 0 : 180;
                    f.Pitch = 0;
                    f.Fire = f.Aim = f.Crouch = f.Jump = f.Slide = f.Work = false;
                    f.Sling.Reset();
                    m_Ground.Place(f.Id, f.Pos, f.Yaw);
                }
            }
            SplitterPos = new Vector3(-1.6f, 0, -33.6f); // near the Breakers' spawn
            Bots.StartRound();
            Bots.Buy();
        }

        public bool Sees(int a, int b)
        {
            Vector3 eye = Fighters[a].Head, body = Vector3.Lerp(Fighters[b].Pos, Fighters[b].Head, .65f);
            return !m_Ground.Blocked(eye, Fighters[b].Head, out _) || !m_Ground.Blocked(eye, body, out _);
        }

        /// <summary>The way out of the spawn is quicker at the start of each round.</summary>
        public float SpeedOf(int i) => Match.Phase == MatchPhase.Action && Match.TimeLeft > KalyeahMatch.ActionTime - BoostTime ? Boost : 1;
        /// <summary>In the Buy Phase everybody stands still. Looking round and buying go on.</summary>
        public bool Frozen => Match.Phase == MatchPhase.Buy;

        public bool CanPlant(int i) => Match.Phase == MatchPhase.Action && Match.Carrier == i && Nav.SiteAt(Fighters[i].Pos) >= 0;
        public bool CanPull(int i) => Match.Phase == MatchPhase.Planted && !Match.IsBreaker(i) && Match.Players[i].Alive && (Fighters[i].Pos - SplitterPos).sqrMagnitude < PullRange * PullRange;

        public void Drop(int i)
        {
            if (!Match.Drop(i)) return;
            m_Dropper = i;
            LayDown();
        }

        /// <summary>A Splitter that fell where nobody can walk comes back to the nearest place where one can.</summary>
        void LayDown()
        {
            int at = Nav.Nearest(SplitterPos);
            if (at >= 0 && (Nav.At[at] - SplitterPos).sqrMagnitude > 1.2f) SplitterPos = Nav.At[at];
        }

        public void Tick(float dt)
        {
            SplitterState before = Match.Splitter;
            Match.Tick(dt);
            Bots.Tick(dt);
            for (int i = 0; i < 10; i++)
            {
                FighterState f = Fighters[i];
                if (!Match.Players[i].Alive) continue;
                // the Splitter: walk over it to take it, hold the button to plant or pull
                if (Match.Splitter == SplitterState.Carried && Match.Carrier == i) SplitterPos = f.Pos;
                float away = (f.Pos - SplitterPos).sqrMagnitude;
                if (m_Dropper == i && away > 2.6f) m_Dropper = -1;
                if (Match.Splitter == SplitterState.Ground && m_Dropper != i && away < PickRange * PickRange && Match.IsBreaker(i)) Match.PickUp(i);
                bool still = f.Vel.sqrMagnitude < 1.5f;
                bool works = f.Work && still && (CanPlant(i) && Planting(i, dt) || CanPull(i) && Match.HoldPull(i, dt));
                if (!f.Work || !still) Match.StopWork(i);
                works |= Match.Worker == i;
                if (f.Sling.Tick(dt, f.Fire && Match.CanAct, f.Aim, !works) && Match.CanAct) Shoot(f);
            }
            for (int i = 0; i < Stones.Length; i++) if (Stones[i].Live) Fly(ref Stones[i], dt);
            if (before == SplitterState.Carried && Match.Splitter == SplitterState.Ground && Match.Carrier < 0) LayDown();
        }

        bool Planting(int i, float dt)
        {
            SplitterPos = Fighters[i].Pos + Look(Fighters[i].Yaw, 0) * .29f; // in front of the knees, where the hands reach it
            return Match.HoldPlant(i, dt);
        }

        /// <summary>Where the stone leaves the slingshot.</summary>
        public static Vector3 Muzzle(FighterState f)
        {
            float y = f.Yaw * Mathf.Deg2Rad;
            return f.Head + new Vector3(Mathf.Sin(y) * .28f, -.16f, Mathf.Cos(y) * .28f);
        }

        void Shoot(FighterState f)
        {
            Vector3 from = Muzzle(f);
            if (m_Ground.Blocked(f.Head, from, out _)) from = f.Head; // the hand is in a wall
            Vector3 dir = f.AimAt.HasValue ? f.AimAt.Value - from : Look(f.Yaw, f.Pitch) * 30;
            if (f.AimAt.HasValue)
                dir.y += .5f * Sling.StoneDrop * dir.sqrMagnitude / (Sling.StoneSpeed * Sling.StoneSpeed); // the crosshair is where it lands
            dir = dir.normalized;
            if (f.Spread > 0)
            {
                float a = Random * 6.2832f, r = Mathf.Tan(f.Spread * Mathf.Deg2Rad) * Mathf.Sqrt(Random);
                Vector3 side = Vector3.Cross(Vector3.up, dir).normalized, up = Vector3.Cross(dir, side);
                dir = (dir + (side * Mathf.Cos(a) + up * Mathf.Sin(a)) * r).normalized;
            }
            int free = 0;
            for (int i = 0; i < Stones.Length; i++) if (!Stones[i].Live) { free = i; break; }
            Stones[free] = new Stone { At = from, From = from, Vel = dir * Sling.StoneSpeed, By = f.Id, Live = true };
            Shot?.Invoke(f.Id);
        }

        public static Vector3 Look(float yaw, float pitch)
        {
            float y = yaw * Mathf.Deg2Rad, p = pitch * Mathf.Deg2Rad;
            return new Vector3(Mathf.Sin(y) * Mathf.Cos(p), -Mathf.Sin(p), Mathf.Cos(y) * Mathf.Cos(p));
        }

        void Fly(ref Stone s, float dt)
        {
            s.Vel.y -= Sling.StoneDrop * dt;
            Vector3 to = s.At + s.Vel * dt;
            bool wall = m_Ground.Blocked(s.At, to, out Vector3 end);
            if (wall) to = end;
            int who = -1, part = 0;
            float near = 2;
            for (int i = s.By < 5 ? 5 : 0, k = 0; k < 5; k++, i++)
            {
                if (!Match.Players[i].Alive) continue;
                int p = Sling.Meets(s.At, to, Fighters[i].Pos, Fighters[i].Head, out float share);
                if (p > 0 && share < near) { near = share; who = i; part = p; }
            }
            if (who >= 0)
            {
                Vector3 at = Vector3.Lerp(s.At, to, near);
                s.Live = false;
                if (Match.CanAct)
                {
                    Match.Hit(who, s.By, Sling.Damage(part, (at - s.From).magnitude));
                    Bots.Hurt(who, s.By);
                }
                StoneHit?.Invoke(s.By, who, part, at);
                return;
            }
            s.At = to;
            s.Age += dt;
            if (wall) { s.Live = false; StoneHit?.Invoke(s.By, -1, 0, to); }
            else if (s.Age > Sling.Reach / Sling.StoneSpeed) s.Live = false;
        }
    }
}

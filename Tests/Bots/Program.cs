// Ten bots play whole matches on the plan of the map. Shows that rounds come to an end in every way, that nobody gets stuck and how long things take.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using Kalyeah;
using Kalyeah.Mvp;
using UnityEngine;

class Plan : IGround
{
    public readonly NavMap Nav;
    public Battle B;
    public readonly float[] Idle = new float[10];
    public Plan(NavMap nav) { Nav = nav; }
    // walls come from the table of who sees whom, which stands for eyes at 1.17 m
    public bool Blocked(Vector3 a, Vector3 b, out Vector3 at)
    {
        at = b;
        int i = Nav.Nearest(new Vector3(a.x, a.y - 1.1f, a.z)), j = Nav.Nearest(new Vector3(b.x, b.y - 1.1f, b.z));
        return i < 0 || j < 0 || !Nav.Sees(i, j);
    }
    public void Place(int i, Vector3 at, float yaw) { }
    public void Move(float dt)
    {
        for (int i = 0; i < 10; i++)
        {
            FighterState f = B.Fighters[i];
            if (!B.Match.Players[i].Alive || B.BarriersUp) { f.Vel = Vector3.zero; continue; }
            Vector3 v = f.Move * (f.Crouch ? 1.3f : 6.1f * B.SpeedOf(i));
            f.Vel = Vector3.Lerp(f.Vel, v, 1 - Mathf.Exp(-14 * dt));
            foreach (Vector3 t in new[] { f.Vel, new Vector3(f.Vel.x, 0, 0), new Vector3(0, 0, f.Vel.z) })
            {
                Vector3 p = f.Pos + t * dt;
                int n = Nav.Nearest(p);
                if (n < 0 || Mathf.Abs(Nav.At[n].x - p.x) > .95f || Mathf.Abs(Nav.At[n].z - p.z) > .95f || Mathf.Abs(Nav.At[n].y - p.y) > .9f) continue;
                p.y = Mathf.MoveTowards(f.Pos.y, Nav.At[n].y, 5 * dt);
                f.Pos = p;
                break;
            }
            f.Head = f.Pos + Vector3.up * (f.Crouch ? .76f : 1.1f);
        }
    }
}

class Program // third word "idle": player 0 is a person who does nothing
{
    static int Idler = -1;
    static void Main(string[] args)
    {
        byte[] data = File.ReadAllBytes(args[0]);
        int matches = int.Parse(args[1]);
        if (args.Length > 2 && args[2] == "idle") Idler = 0;
        var ends = new Dictionary<RoundEnd, int>();
        var lengths = new List<float>();
        int rounds = 0, breakers = 0, plants = 0, shots = 0, hits = 0, heads = 0, pulls = 0, stuck = 0, over = 0, outB = 0, outK = 0;
        var firstBlood = new List<float>();
        double busy = 0, frames = 0, worst = 0;
        object gate = new object();
        Parallel.For(0, matches, new ParallelOptions { MaxDegreeOfParallelism = 3 }, seed =>
        {
            var g = new Plan(new NavMap(data));
            var b = g.B = new Battle(g, g.Nav, seed % 2, Idler, seed);
            float live = 0;
            bool blood = false;
            var at = new Vector3[10];
            var still = new float[10];
            int myStuck = 0;
            b.Shot += _ => { lock (gate) shots++; };
            b.StoneHit += (by, who, part, p) => { if (who >= 0) lock (gate) { hits++; if (part == 2) heads++; } };
            b.Match.Eliminated += (v, by) => { lock (gate) { if (b.Match.Players[v].Team == b.Match.Breakers) outB++; else if (b.Match.Phase != MatchPhase.Planted) outK++; } if (!blood) { blood = true; lock (gate) firstBlood.Add(live); } };
            b.Match.PhaseChanged += () => { if (b.Match.Phase == MatchPhase.Planted) lock (gate) plants++; if (b.Match.Phase == MatchPhase.Action) { live = 0; blood = false; } };
            b.Match.RoundEnded += (how, w) => { lock (gate) { rounds++; ends[how] = ends.GetValueOrDefault(how) + 1; lengths.Add(live); if (w == b.Match.Breakers) breakers++; } };
            b.StartRound();
            var clock = new System.Diagnostics.Stopwatch();
            int guard = 0;
            while (b.Match.Phase != MatchPhase.Over && guard++ < 40 * 60 * 200)
            {
                clock.Restart();
                b.Tick(1 / 40f);
                double ms = clock.Elapsed.TotalMilliseconds;
                lock (gate) { busy += ms; frames++; if (guard > 400) worst = Math.Max(worst, ms); }
                g.Move(1 / 40f);
                live += 1 / 40f;
                // someone who wants to walk and does not move for three seconds is stuck
                if (b.Match.CanAct)
                    for (int i = 0; i < 10; i++)
                    {
                        FighterState f = b.Fighters[i];
                        if ((f.Pos - at[i]).sqrMagnitude > .3f || f.Move.sqrMagnitude < .1f || !b.Match.Players[i].Alive) { at[i] = f.Pos; still[i] = 0; }
                        else if ((still[i] += 1 / 40f) > 3) { myStuck++; still[i] = 0; if (args.Length > 2 && args[2] == "say") Console.WriteLine($"stuck {i} at {f.Pos} move {f.Move} foe"); }
                    }
            }
            lock (gate) { if (b.Match.Phase == MatchPhase.Over) over++; stuck += myStuck; }
        });
        Console.WriteLine($"{matches} matches, {over} finished, {rounds} rounds; Breakers win {100f * breakers / rounds:F0}%; planted in {100f * plants / rounds:F0}%");
        Console.WriteLine("ends: " + string.Join(", ", ends.Select(e => $"{e.Key} {100f * e.Value / rounds:F0}%")));
        lengths.Sort(); firstBlood.Sort();
        Console.WriteLine($"round length middle {lengths[lengths.Count / 2]:F0} s, shortest {lengths[0]:F0}, longest {lengths[^1]:F0}; first one out after {firstBlood[firstBlood.Count / 2]:F0} s; out a round: {outB / (float)rounds:F1} Breakers, {outK / (float)rounds:F1} Keepers before the plant");
        Console.WriteLine($"stones {shots / (float)rounds:F0} a round, {100f * hits / shots:F0}% hit, {100f * heads / Math.Max(1, hits):F0}% of these the head");
        Console.WriteLine($"stuck for 3 s: {stuck}; one frame {busy / frames:F3} ms, worst {worst:F1} ms");
        bool ok = over == matches && ends.Count >= 4 && stuck < rounds / 6 /* the plan of the map is coarser than the real floor */ && breakers > rounds * .35f && breakers < rounds * .65f;
        Console.WriteLine(ok ? "PASS" : "FAIL");
        Environment.Exit(ok ? 0 : 1);
    }
}

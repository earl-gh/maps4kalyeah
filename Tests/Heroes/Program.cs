// dotnet run --project Tests/Heroes -- HERO.bytes OUT clip:seconds:low:up[:pitch][,clip:...] ... : plays poses with the game's own code and writes the skinned points
// (float32 place and normal, hero space) of every pose, so they can be drawn beside the original. Without poses: times the pose code.
using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using Kalyeah;
using UnityEngine;

var d = new HeroData(File.ReadAllBytes(args[0]));
var pose = new HeroPose(d);
var m = new float[d.bones * 12];
if (args.Length < 3)
{
    var c = d.clips.Values.ToArray(); var sw = Stopwatch.StartNew(); const int N = 20000;
    for (int i = 0; i < N; i++) { pose.Begin(); pose.Add(c[i % c.Length], i * .01f, .5f, 0f); pose.Add(c[(i + 3) % c.Length], i * .01f, .5f, .5f); pose.Add(c[(i + 7) % c.Length], i * .01f, 0f, .5f); pose.End(.4f); pose.Write(m, 0); }
    Console.WriteLine($"{d.bones} bones, three clips mixed: {sw.Elapsed.TotalMilliseconds * 1000 / N:F1} microseconds a pose here"); return;
}
using var o = new BinaryWriter(File.Create(args[1]));
foreach (string a in args.Skip(2))
{
    pose.Begin(); float pitch = 0;
    foreach (string s in a.Split(',')) { var p = s.Split(':'); float F(int i) => float.Parse(p[i], CultureInfo.InvariantCulture); pose.Add(d.clips[p[0]], F(1), F(2), F(3)); if (p.Length > 4) pitch = F(4); }
    pose.End(pitch); pose.Write(m, 0);
    var l = d.lods[0];
    for (int i = 0; i < l.count; i++)
    {
        int at = i * HeroData.PointSize; float x = BitConverter.ToSingle(l.points, at), y = BitConverter.ToSingle(l.points, at + 4), z = BitConverter.ToSingle(l.points, at + 8), nx = (sbyte)l.points[at + 12] / 127f, ny = (sbyte)l.points[at + 13] / 127f, nz = (sbyte)l.points[at + 14] / 127f; Vector3 r = default, n = default;
        for (int k = 0; k < 4; k++) { float w = l.points[at + 32 + k] / 255f; int b = l.points[at + 28 + k] * 12; if (w <= 0) continue; n += w * new Vector3(m[b] * nx + m[b + 1] * ny + m[b + 2] * nz, m[b + 4] * nx + m[b + 5] * ny + m[b + 6] * nz, m[b + 8] * nx + m[b + 9] * ny + m[b + 10] * nz); r += w * new Vector3(m[b] * x + m[b + 1] * y + m[b + 2] * z + m[b + 3], m[b + 4] * x + m[b + 5] * y + m[b + 6] * z + m[b + 7], m[b + 8] * x + m[b + 9] * y + m[b + 10] * z + m[b + 11]); }
        o.Write(r.x); o.Write(r.y); o.Write(r.z); o.Write(n.x); o.Write(n.y); o.Write(n.z);
    }
}

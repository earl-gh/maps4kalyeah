using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
using UnityEngine;

namespace Kalyeah
{
    /// <summary>
    /// One hero as SourceArt/HEROES/export.py writes it: bones, recorded clips and three meshes.
    /// Turns are measured from the rest picture, in hero space for the body and against their parent for free pieces (cloth, hair, bands).
    /// </summary>
    public sealed class HeroData
    {
        public sealed class Clip
        {
            public string name;
            public float fps;
            public bool loop;
            public int frames;
            public short[] turns, places; // frames x bones x 4, frames x (hips + free) x 3
            public float placeScale;
            public float Length => loop ? frames / fps : (frames - 1) / fps;
        }

        public struct Lod { public byte[] points; public int count; public ushort[] triangles; }

        public const int PointSize = 36; // place 12, normal 4, tangent 4, colour 4, picture 4, bones 4, weights 4

        public readonly string[] names;
        public readonly int[] parent;
        public readonly bool[] upper;
        public readonly Vector3[] rest;
        public readonly int bones, free;
        public readonly Vector3 stone; // between the fingers, from the right hand, in the rest turn
        public readonly Vector3 splitter; // where it stands for the kneeling hero whose hand holds it
        public readonly Dictionary<string, Clip> clips = new Dictionary<string, Clip>();
        public readonly Lod[] lods;

        public int Body => bones - free;
        public int Find(string bone) => Array.IndexOf(names, bone);

        public HeroData(byte[] file)
        {
            int at = 4;
            if (Encoding.ASCII.GetString(file, 0, 4) != "KHR1")
                throw new InvalidOperationException("Not a hero file.");
            int Int() { int v = BitConverter.ToInt32(file, at); at += 4; return v; }
            float Float() { float v = BitConverter.ToSingle(file, at); at += 4; return v; }
            string Text() { int n = file[at++]; string s = Encoding.ASCII.GetString(file, at, n); at += n; return s; }
            Vector3 Vec() => new Vector3(Float(), Float(), Float());
            T[] Block<T>(int n) where T : struct
            {
                var a = new T[n];
                int size = n * Marshal.SizeOf<T>();
                Buffer.BlockCopy(file, at, a, 0, size);
                at += size;
                return a;
            }
            bones = Int();
            free = Int();
            int clipCount = Int();
            names = new string[bones];
            parent = new int[bones];
            upper = new bool[bones];
            rest = new Vector3[bones];
            for (int i = 0; i < bones; i++)
            {
                names[i] = Text();
                parent[i] = BitConverter.ToInt16(file, at);
                at += 2;
                upper[i] = file[at++] != 0;
                rest[i] = Vec();
            }
            stone = Vec();
            splitter = new Vector3(Float(), 0, Float());
            for (int i = 0; i < clipCount; i++)
            {
                var c = new Clip { name = Text(), fps = Float(), loop = file[at++] != 0, frames = Int() };
                c.placeScale = Float() / 32767f;
                c.turns = Block<short>(c.frames * bones * 4);
                c.places = Block<short>(c.frames * (free + 1) * 3);
                clips[c.name] = c;
            }
            lods = new Lod[Int()];
            for (int i = 0; i < lods.Length; i++)
            {
                int points = Int(), corners = Int();
                lods[i] = new Lod { count = points, points = Block<byte>(points * PointSize), triangles = Block<ushort>(corners) };
                // the file keeps the order of the hero pages; in Unity's mirrored axes that order shows the back
                ushort[] t = lods[i].triangles;
                for (int k = 0; k < corners; k += 3) (t[k + 1], t[k + 2]) = (t[k + 2], t[k + 1]);
            }
        }
    }
}

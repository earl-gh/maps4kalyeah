using System;
using System.Collections;
using System.IO;
using System.Linq;
using Branch.Gameplay;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Branch.Rendering
{
    /// <summary>
    /// Films the finished map: one picture per pose of film.json, no hero and no HUD. Runs as a small player of its own, so many
    /// machines can film side by side without a Unity licence. The film workflow copies this file into Assets for its own run: it is never part of the game.
    /// Arguments: -film film.json -part 2/16 -step 1 -out folder.
    /// </summary>
    public sealed class BranchFilm : MonoBehaviour
    {
        [Serializable] public class Frame { public string shot; public float[] a, b; public float fov, fov2, focus, shiver, blur; }
        [Serializable] public class Film { public int fps; public Frame[] frames; }

        private const int Wide = 1920, High = 1080;
        private const float Shutter = 0.5f; // open for half of each frame, like a film camera

        private Film _film;
        private Camera _camera;
        private BranchTimeSeam _seam;
        private DepthOfField _focus;
        private RenderTexture _target;
        private Texture2D _read;
        private readonly float[] _sum = new float[Wide * High * 3];
        private readonly float[] _linear = Enumerable.Range(0, 256).Select(i => Mathf.GammaToLinearSpace(i / 255f)).ToArray();
        private readonly byte[] _gamma = Enumerable.Range(0, 4097).Select(i => (byte)Mathf.RoundToInt(255f * Mathf.LinearToGammaSpace(i / 4096f))).ToArray();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Begin() => new GameObject("Film").AddComponent<BranchFilm>();

        private static string Argument(string name, string other)
        {
            string[] all = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(all, name);
            return i >= 0 && i + 1 < all.Length ? all[i + 1] : other;
        }

        private IEnumerator Start()
        {
            _film = JsonUtility.FromJson<Film>(File.ReadAllText(Argument("-film", "film.json")));
            string folder = Argument("-out", "frames");
            Directory.CreateDirectory(folder);
            int step = int.Parse(Argument("-step", "1"));
            int[] share = Argument("-part", "1/1").Split('/').Select(int.Parse).ToArray();
            int from = Edge(share[0] - 1, share[1]), to = Edge(share[0], share[1]);
            // One turn of the player for each frame of the film from the first one on, so glow and leaves move on without a break between the parts.
            Time.captureFramerate = _film.fps;
            Prepare();
            Debug.Log($"[V10 FILM] frames {from} to {to - 1} of {_film.frames.Length}, {_film.frames.Sum(Samples)} pictures in all, {SystemInfo.graphicsDeviceName}");
            for (int i = 0; i < 5; i++)
                yield return null;
            for (int i = 0; i < to; i++)
            {
                yield return null;
                if (i < from || i % step != 0)
                    continue;
                float began = Time.realtimeSinceStartup;
                Shoot(_film.frames[i], $"{folder}/{i:00000}.jpg");
                if (i % 24 == 0)
                    Debug.Log($"[V10 FILM] {i} {_film.frames[i].shot}, {Samples(_film.frames[i])} pictures in {Time.realtimeSinceStartup - began:F1} s");
            }
            Debug.Log("[V10 FILM] done");
            Application.Quit(0);
        }

        /// <summary>Equal work, not equal counts: fast frames need more pictures than slow ones.</summary>
        private int Edge(int part, int parts)
        {
            int all = _film.frames.Sum(Samples), sum = 0, i = 0;
            while (i < _film.frames.Length && sum * (long)parts < all * (long)part)
                sum += Samples(_film.frames[i++]);
            return i;
        }

        /// <summary>Enough pictures that the smear has no steps, and always some, so that edges are smooth.</summary>
        private static int Samples(Frame f) => Mathf.Clamp(Mathf.CeilToInt(f.blur / 7f), 6, 16);

        private void Prepare()
        {
            _camera = Camera.main;
            foreach (MonoBehaviour b in _camera.GetComponents<MonoBehaviour>())
                if (!(b is UniversalAdditionalCameraData))
                    b.enabled = false; // nothing but the film moves this camera
            _camera.enabled = false;
            _camera.nearClipPlane = 0.03f;
            foreach (Canvas c in FindObjectsByType<Canvas>(FindObjectsInactive.Exclude))
                c.enabled = false;
            foreach (Renderer r in FindAnyObjectByType<DeadlockHeroController>().GetComponentsInChildren<Renderer>(true))
                r.enabled = false;
            var table = FindAnyObjectByType<BranchVisibility>(); // the whole map, every model at full detail
            table.hideNothing = table.fullDetail = true;
            table.Redraw(_camera.transform.position);

            _seam = FindAnyObjectByType<BranchTimeSeam>();
            var lens = new GameObject("Film_Lens").AddComponent<Volume>();
            lens.isGlobal = true;
            lens.priority = 50f;
            _focus = lens.profile.Add<DepthOfField>();
            _focus.mode.Override(DepthOfFieldMode.Bokeh);
            _focus.focalLength.Override(50f);
            _focus.aperture.Override(4f);
            _focus.focusDistance.Override(10f);
            _target = new RenderTexture(Wide, High, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            _read = new Texture2D(Wide, High, TextureFormat.RGB24, false);
        }

        private static Vector3 At(float[] v, int i) => new Vector3(v[i], v[i + 1], v[i + 2]);

        private void Shoot(Frame f, string file)
        {
            int count = Samples(f);
            Array.Clear(_sum, 0, _sum.Length);
            for (int k = 0; k < count; k++)
            {
                float t = (k + 0.5f) / count * Shutter;
                Vector3 eye = Vector3.Lerp(At(f.a, 0), At(f.b, 0), t);
                Quaternion turn = Quaternion.Slerp(Quaternion.LookRotation(At(f.a, 3), At(f.a, 6)), Quaternion.LookRotation(At(f.b, 3), At(f.b, 6)), t);
                float fov = Mathf.Lerp(f.fov, f.fov2, t), pixel = fov / High;
                // Less than a pixel to the side each time: the average has clean edges.
                turn *= Quaternion.Euler(((k * 0.618f + 0.5f) % 1f - 0.5f) * pixel, ((k + 0.5f) / count - 0.5f) * pixel, 0f);
                _camera.transform.SetPositionAndRotation(eye, turn);
                _camera.fieldOfView = fov;
                _seam.past.weight = _seam.PastAt(eye.x);
                _seam.shiver.weight = f.shiver;
                _focus.active = f.focus > 0.01f;
                _focus.focusDistance.value = f.focus;
                _camera.UpdateVolumeStack(_camera.GetUniversalAdditionalCameraData());
                RenderPipeline.SubmitRenderRequest(_camera, new RenderPipeline.StandardRequest { destination = _target });
                RenderTexture.active = _target;
                _read.ReadPixels(new Rect(0, 0, Wide, High), 0, 0);
                RenderTexture.active = null;
                var raw = _read.GetRawTextureData<byte>();
                for (int i = 0; i < _sum.Length; i++)
                    _sum[i] += _linear[raw[i]];
            }
            var done = _read.GetRawTextureData<byte>();
            for (int i = 0; i < _sum.Length; i++)
                done[i] = _gamma[(int)(_sum[i] / count * 4096f + 0.5f)];
            File.WriteAllBytes(file, _read.EncodeToJPG(96));
        }
    }
}

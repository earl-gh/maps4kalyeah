using System;
using System.IO;
using System.Linq;
using Branch.Gameplay;
using Branch.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Branch.Editor
{
    /// <summary>
    /// Films the finished map: one picture per pose of SourceArt/BRANCH_V10/film/film.json, no hero and no HUD.
    /// The film workflow copies this file into Assets for its own run, so it is never part of the game.
    /// FILM_PART "2/3" films the second third, FILM_STEP 24 films every 24th frame. Pictures land in Builds/Film.
    /// </summary>
    public static class BranchV10Film
    {
        [Serializable] public class Frame { public string shot; public float[] a, b; public float fov, fov2, focus, shiver, blur; }
        [Serializable] public class Film { public int fps; public Frame[] frames; }

        private const string Running = "BranchV10Film.Running", Out = "Builds/Film";
        private const int Wide = 1920, High = 1080;
        private const float Shutter = 0.5f; // open for half of each frame, like a film camera

        private static Film s_Film;
        private static int s_At, s_End, s_Step, s_Wait = 5;
        private static double s_Start;
        private static Camera s_Camera;
        private static BranchTimeSeam s_Seam;
        private static DepthOfField s_Focus;
        private static RenderTexture s_Target;
        private static Texture2D s_Read;
        private static readonly float[] s_Sum = new float[Wide * High * 3];
        private static readonly float[] s_Linear = Enumerable.Range(0, 256).Select(i => Mathf.GammaToLinearSpace(i / 255f)).ToArray();
        private static byte[] s_Gamma;

        public static void Run()
        {
            EditorSceneManager.OpenScene(BranchV10Corner.ScenePath);
            SessionState.SetBool(Running, true);
            EditorApplication.EnterPlaymode();
        }

        [InitializeOnLoadMethod]
        private static void Resume()
        {
            if (!SessionState.GetBool(Running, false))
                return;
            EditorApplication.playModeStateChanged += change =>
            {
                if (change == PlayModeStateChange.EnteredPlayMode)
                    EditorApplication.update += Tick;
            };
        }

        private static void Tick()
        {
            try
            {
                if (s_Wait == 5)
                    Prepare();
                if (s_Wait-- > 0) // a few frames for the scene to wake up
                    return;
                s_Wait = 0;
                if (s_At < s_End)
                {
                    Shoot(s_At);
                    s_At += s_Step;
                    return;
                }
                Stop(0);
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                Stop(1);
            }
        }

        private static void Stop(int code)
        {
            EditorApplication.update -= Tick;
            SessionState.SetBool(Running, false);
            Debug.Log($"[V10 FILM] stopped at {s_At} after {EditorApplication.timeSinceStartup - s_Start:F0} s");
            EditorApplication.Exit(code);
        }

        private static void Prepare()
        {
            Directory.CreateDirectory(Out);
            s_Film = JsonUtility.FromJson<Film>(File.ReadAllText("SourceArt/BRANCH_V10/film/film.json"));
            s_Step = int.TryParse(Environment.GetEnvironmentVariable("FILM_STEP"), out int step) && step > 0 ? step : 1;
            int part = 1, parts = 1;
            string[] share = (Environment.GetEnvironmentVariable("FILM_PART") ?? "").Split('/');
            if (share.Length == 2)
                (part, parts) = (int.Parse(share[0]), int.Parse(share[1]));
            (s_At, s_End) = (Start(part - 1, parts), Start(part, parts));
            s_At = (s_At + s_Step - 1) / s_Step * s_Step;

            Time.captureFramerate = s_Film.fps;
            QualitySettings.SetQualityLevel(1, true); // the look that the map is judged on
            var pipe = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
            pipe.renderScale = 1f;
            pipe.msaaSampleCount = 4;

            s_Camera = Camera.main;
            foreach (MonoBehaviour b in s_Camera.GetComponents<MonoBehaviour>())
                if (!(b is UniversalAdditionalCameraData))
                    b.enabled = false; // nothing but the film moves this camera
            s_Camera.enabled = false;
            s_Camera.nearClipPlane = 0.03f;
            s_Camera.farClipPlane = Mathf.Max(s_Camera.farClipPlane, 400f);
            foreach (Canvas c in UnityEngine.Object.FindObjectsByType<Canvas>(FindObjectsInactive.Exclude))
                c.enabled = false;
            var hero = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
            foreach (Renderer r in hero.GetComponentsInChildren<Renderer>(true))
                r.enabled = false;
            var table = UnityEngine.Object.FindAnyObjectByType<BranchVisibility>();
            table.hideNothing = table.fullDetail = true;
            table.Redraw(s_Camera.transform.position);
            table.enabled = true;

            s_Seam = UnityEngine.Object.FindAnyObjectByType<BranchTimeSeam>();
            var lens = new GameObject("Film_Lens").AddComponent<Volume>();
            lens.isGlobal = true;
            lens.priority = 50f;
            s_Focus = lens.profile.Add<DepthOfField>();
            s_Focus.mode.Override(DepthOfFieldMode.Bokeh);
            s_Focus.focalLength.Override(50f);
            s_Focus.aperture.Override(4f);
            s_Focus.focusDistance.Override(10f);

            s_Target = new RenderTexture(Wide, High, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            s_Read = new Texture2D(Wide, High, TextureFormat.RGB24, false);
            s_Gamma = Enumerable.Range(0, 4097).Select(i => (byte)Mathf.RoundToInt(255f * Mathf.LinearToGammaSpace(i / 4096f))).ToArray();
            s_Start = EditorApplication.timeSinceStartup;
            Debug.Log($"[V10 FILM] part {part} of {parts}: frames {s_At} to {s_End - 1} of {s_Film.frames.Length}, {s_Film.frames.Sum(Samples)} pictures in all");
        }

        /// <summary>Equal work, not equal counts: fast frames need more pictures than slow ones.</summary>
        private static int Start(int part, int parts)
        {
            int all = s_Film.frames.Sum(Samples), sum = 0, i = 0;
            while (i < s_Film.frames.Length && sum * parts < all * part)
                sum += Samples(s_Film.frames[i++]);
            return i;
        }

        /// <summary>Enough pictures that the smear has no steps, and always a few so that edges are smooth.</summary>
        private static int Samples(Frame f) => Mathf.Clamp(Mathf.CeilToInt(f.blur / 7f), 2, 12);

        private static void Shoot(int index)
        {
            Frame f = s_Film.frames[index];
            int count = Samples(f);
            Array.Clear(s_Sum, 0, s_Sum.Length);
            for (int k = 0; k < count; k++)
            {
                float t = (k + 0.5f) / count * Shutter;
                Vector3 At(float[] v, int i) => new Vector3(v[i], v[i + 1], v[i + 2]);
                Vector3 eye = Vector3.Lerp(At(f.a, 0), At(f.b, 0), t);
                Quaternion turn = Quaternion.Slerp(Quaternion.LookRotation(At(f.a, 3), At(f.a, 6)), Quaternion.LookRotation(At(f.b, 3), At(f.b, 6)), t);
                float fov = Mathf.Lerp(f.fov, f.fov2, t), pixel = fov / High;
                // Less than a pixel to the side each time: the average has clean edges.
                turn *= Quaternion.Euler(((k * 0.618f + 0.5f) % 1f - 0.5f) * pixel, ((k + 0.5f) / count - 0.5f) * pixel, 0f);
                s_Camera.transform.SetPositionAndRotation(eye, turn);
                s_Camera.fieldOfView = fov;
                s_Seam.past.weight = s_Seam.PastAt(eye.x);
                s_Seam.shiver.weight = f.shiver;
                s_Focus.active = f.focus > 0.01f;
                s_Focus.focusDistance.value = f.focus;
                s_Camera.UpdateVolumeStack(s_Camera.GetUniversalAdditionalCameraData());
                RenderPipeline.SubmitRenderRequest(s_Camera, new RenderPipeline.StandardRequest { destination = s_Target });
                RenderTexture.active = s_Target;
                s_Read.ReadPixels(new Rect(0, 0, Wide, High), 0, 0);
                RenderTexture.active = null;
                var raw = s_Read.GetRawTextureData<byte>();
                for (int i = 0; i < s_Sum.Length; i++)
                    s_Sum[i] += s_Linear[raw[i]];
            }
            var done = s_Read.GetRawTextureData<byte>();
            for (int i = 0; i < s_Sum.Length; i++)
                done[i] = s_Gamma[(int)(s_Sum[i] / count * 4096f + 0.5f)];
            File.WriteAllBytes($"{Out}/{index:00000}.jpg", s_Read.EncodeToJPG(96));
            if (index % 48 == 0 || s_Step > 1)
                Debug.Log($"[V10 FILM] {index} {f.shot}, {count} pictures, {EditorApplication.timeSinceStartup - s_Start:F0} s");
        }
    }
}

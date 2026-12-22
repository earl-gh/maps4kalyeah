using System;
using System.Collections.Generic;
using System.IO;
using Branch.Gameplay;
using Branch.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Branch.Editor
{
    /// <summary>
    /// Plays the corner by itself: measures every camera, then photographs the key views through the phone shader.
    /// Command line: -executeMethod Branch.Editor.BranchV10Review.Run (without -quit). Pictures land in Builds/Review.
    /// </summary>
    public static class BranchV10Review
    {
        private const string Running = "BranchV10Review.Running";
        private const string Out = "Builds/Review";

        private static readonly (string id, Vector3 at, Vector3 look)[] Views =
        {
            ("02_a_long", new Vector3(-28.9f, 0f, -14.2f), new Vector3(-29.2f, 1.8f, -2.6f)),
            ("03_a_site", new Vector3(-29.8f, 0f, 6.4f), new Vector3(-26.0f, 2.9f, 18.0f)),
            ("04_imprenta", new Vector3(-14.1f, 0f, -6.8f), new Vector3(-14.3f, 2.3f, 2.0f)),
            ("06_azotea", new Vector3(-15.75f, 3.8f, 15.4f), new Vector3(-26.3f, 0.9f, 15.4f))
        };

        private static readonly (string id, Vector3 eye, Vector3 look, float fov)[] Closeups =
        {
            ("21_fountain", new Vector3(-23.6f, 1.5f, 11.6f), new Vector3(-26.2f, 1.75f, 16.6f), 44f),
            ("31_tranvia", new Vector3(-32.4f, 1.6f, -9.2f), new Vector3(-28.9f, 1.9f, -2.6f), 56f),
            ("32_bridge_a", new Vector3(-19.0f, 3.4f, 9.6f), new Vector3(-26.5f, 0.6f, 17.6f), 56f),
            ("33_bridge_b", new Vector3(21.4f, 2.6f, 10.0f), new Vector3(27.0f, 1.2f, 17.4f), 56f),
            ("34_street_b", new Vector3(21.6f, 1.6f, -16.0f), new Vector3(20.6f, 2.8f, -4.0f), 56f),
            ("35_arcade", new Vector3(-26.0f, 1.6f, 20.6f), new Vector3(-22.6f, 3.2f, 27.0f), 60f),
            ("36_vista_west", new Vector3(-15.4f, 5.6f, 16.0f), new Vector3(-60f, 9.0f, 24f), 60f),
            ("37_vista_east", new Vector3(9.0f, 5.6f, 16.0f), new Vector3(60f, 12.0f, 24f), 60f),
            ("38_mid", new Vector3(-1.0f, 1.6f, 22.6f), new Vector3(0.6f, 3.2f, 0.0f), 60f),
            ("43_past_from_now", new Vector3(7f, 1.6f, 2f), new Vector3(-9f, 2.0f, -3.8f), 60f),
            ("44_now_from_past", new Vector3(-5f, 1.6f, 5f), new Vector3(9f, 2.2f, -0.1f), 60f),
            ("45_tram_end", new Vector3(-31.6f, 1.6f, 4.6f), new Vector3(-28.7f, 1.3f, 0.2f), 52f),
            ("46_flower_stall", new Vector3(-18.6f, 1.6f, 10.6f), new Vector3(-21.6f, 1.6f, 14.4f), 50f),
            ("47_tree_b", new Vector3(30.2f, 1.6f, 17.6f), new Vector3(33.4f, 3.0f, 22.6f), 64f),
            ("48_tiket", new Vector3(21.6f, 1.6f, 11.6f), new Vector3(26.0f, 2.2f, 16.6f), 60f),
            ("41_sanglaan", new Vector3(23.2f, 2.2f, -9.2f), new Vector3(19.3f, 2.7f, -9.0f), 60f),
            ("42_relojero", new Vector3(-27.4f, 1.7f, -13.5f), new Vector3(-34.5f, 2.6f, -3.5f), 50f),
            ("22_sign", new Vector3(-13.6f, 1.5f, -4.6f), new Vector3(-13.6f, 3.2f, 0.6f), 56f),
            ("23_street", new Vector3(-14.6f, 1.6f, -14.5f), new Vector3(-14.4f, 2.6f, 0f), 56f),
            ("24_hell", new Vector3(-23.4f, 1.5f, 17.4f), new Vector3(-16.5f, 2.4f, 17.6f), 62f)
        };

        private static IEnumerator<float> s_Script;
        private static double s_WakeAt;
        private static int s_Bad;
        private static (string id, long count) s_Heaviest;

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
                if (change != PlayModeStateChange.EnteredPlayMode)
                    return;
                Directory.CreateDirectory(Out);
                s_Script = Steps();
                EditorApplication.update += Tick;
            };
        }

        private static void Tick()
        {
            if (Time.timeAsDouble < s_WakeAt)
                return;
            try
            {
                if (s_Script.MoveNext())
                {
                    s_WakeAt = Time.timeAsDouble + s_Script.Current;
                    return;
                }
            }
            catch (Exception e)
            {
                Debug.LogException(e);
                s_Bad++;
            }
            EditorApplication.update -= Tick;
            SessionState.SetBool(Running, false);
            Debug.Log($"[V10 CHECK] finished, {s_Bad} failed; heaviest view {s_Heaviest.id} with {s_Heaviest.count} triangles");
            EditorApplication.Exit(s_Bad == 0 ? 0 : 1);
        }

        private static void Check(string what, float got, float want, float slack)
        {
            bool ok = Mathf.Abs(got - want) <= slack;
            if (!ok)
                s_Bad++;
            Debug.Log($"[V10 CHECK] {(ok ? "ok  " : "FAIL")} {what}: {got:F3}, wanted {want:F3} within {slack:F3}");
        }

        private static void CheckTrue(string what, bool ok) => Check(what, ok ? 1f : 0f, 1f, 0f);

        private static IEnumerator<float> Steps()
        {
            Time.captureFramerate = 60; // game time steps like a 60 FPS phone, however slow this machine is
            QualitySettings.SetQualityLevel(1, true); // Android_Med, the phone tier the plan is judged on
            var hero = UnityEngine.Object.FindAnyObjectByType<DeadlockHeroController>();
            var rig = UnityEngine.Object.FindAnyObjectByType<DeadlockCameraRig>();
            var rounds = UnityEngine.Object.FindAnyObjectByType<BranchRoundManager>();
            BranchPlayerSettings.RightShoulder = true;
            BranchPlayerSettings.ReducedCameraMotion = false;
            yield return 0.6f;
            Camera cam = Camera.main;

            // Cameras, standing in the open plaza.
            var open = new Vector3(-29.6f, 0.05f, 12.6f);
            hero.TeleportTo(open, Quaternion.Euler(0f, 180f, 0f));
            yield return 0.8f;
            CheckTrue("hero stands on the ground", hero.IsGrounded);
            Check("hip boom", rig.thirdPersonFollow.CameraDistance, 2.40f, 0.02f);
            Check("hip view angle", cam.fieldOfView, 56f, 0.2f);
            rig.SetShoulderAim(true);
            yield return 0.5f;
            Check("shoulder aim boom", rig.thirdPersonFollow.CameraDistance, 1.90f, 0.02f);
            Check("shoulder aim view angle", cam.fieldOfView, 48f, 0.2f);
            CheckTrue("shoulder aim is not ADS", rig.IsShoulderAim && !rig.IsAds);
            rig.SetAds(true);
            yield return 0.5f;
            Check("ADS boom", rig.thirdPersonFollow.CameraDistance, 1.50f, 0.02f);
            Check("ADS view angle", cam.fieldOfView, 40f, 0.2f);
            rig.SetAds(false);
            rig.SetShoulderAim(false);
            yield return 0.5f;

            // Shoulder side is saved at once but waits for the next round.
            rounds.SkipBuyPhaseNow();
            BranchPlayerSettings.RightShoulder = false;
            yield return 0.4f;
            CheckTrue("shoulder waits during a live round", rig.IsRightShoulder);
            rounds.StartRound(2, false);
            yield return 0.5f;
            CheckTrue("shoulder changes next round", !rig.IsRightShoulder);
            Check("camera is on the left", rig.CameraSide, 0f, 0.01f);
            BranchPlayerSettings.RightShoulder = true;
            yield return 0.5f;
            Check("buy phase change is immediate", rig.CameraSide, 1f, 0.01f);
            rounds.SkipBuyPhaseNow();

            foreach (int fps in new[] { 60, 30 })
            {
                Time.captureFramerate = fps;
                foreach (float step in Speed(hero, rig, cam, open, true, fps)) yield return step;
                foreach (float step in Speed(hero, rig, cam, open, false, fps)) yield return step;
            }
            Time.captureFramerate = 60;
            foreach (float step in Walls(hero, rig, cam)) yield return step;
            foreach (float step in Crossing(hero)) yield return step;

            // Stills jump across the seam, which no player can do, so the crossing effect rests while they are taken.
            UnityEngine.Object.FindAnyObjectByType<BranchTimeSeam>().shiver.weight = 0f;
            UnityEngine.Object.FindAnyObjectByType<BranchTimeSeam>().shiver.enabled = false;
            // The slight vignette belongs to 1896 only.
            {
                var seam = UnityEngine.Object.FindAnyObjectByType<BranchTimeSeam>();
                CheckTrue("the 1896 vignette is in the scene", seam.past != null);
                hero.TeleportTo(new Vector3(-14f, 0.05f, -4f), Quaternion.identity);
                yield return 1f;
                Check("the vignette is on in 1896", seam.past.weight, 1f, 0.02f);
                hero.TeleportTo(new Vector3(16f, 0.05f, -24f), Quaternion.identity);
                yield return 1f;
                Check("the vignette is off in 2026", seam.past.weight, 0f, 0.02f);
            }
            // Key views through the real rig, in each aiming state.
            foreach (var v in Views)
            {
                hero.TeleportTo(v.at + Vector3.up * 0.05f, Quaternion.identity);
                Vector3 to = v.look - (v.at + Vector3.up * 1.18f);
                rig.SetYawPitch(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, -Mathf.Atan2(to.y, new Vector2(to.x, to.z).magnitude) * Mathf.Rad2Deg);
                yield return 1.2f;
                HeroIsLit(hero, v.id);
                Shoot(cam, v.id);
                if (v.id != "04_imprenta" && v.id != "03_a_site")
                    continue;
                rig.SetShoulderAim(true);
                yield return 0.5f;
                Shoot(cam, v.id + "_shoulder");
                rig.SetAds(true);
                yield return 0.5f;
                Shoot(cam, v.id + "_ads");
                ShootWithHud(cam, v.id + "_ads_hud");
                rig.SetAds(false);
                rig.SetShoulderAim(false);
                yield return 0.5f;
                ShootWithHud(cam, v.id + "_hud");
            }

            var panel = UnityEngine.Object.FindAnyObjectByType<BranchSettingsPanel>();
            panel.Show(true);
            yield return 0.2f;
            ShootWithHud(cam, "30_settings");
            panel.Show(false);

            var brain = cam.GetComponent<Unity.Cinemachine.CinemachineBrain>();
            brain.enabled = false;
            hero.visualRoot.gameObject.SetActive(false);
            foreach (var c in Closeups)
            {
                cam.transform.position = c.eye;
                cam.transform.LookAt(c.look);
                cam.fieldOfView = c.fov;
                yield return 0.1f;
                Shoot(cam, c.id);
            }
        }

        private static IEnumerable<float> Speed(DeadlockHeroController hero, DeadlockCameraRig rig, Camera cam, Vector3 from, bool dash, int fps)
        {
            string name = (dash ? "dash" : "slide") + " at " + fps + " FPS";
            hero.TeleportTo(from, Quaternion.Euler(0f, 180f, 0f));
            yield return 0.8f;
            float yaw = rig.Yaw, lag = 0f, wide = 0f;
            hero.NotifyEliminationForSignatureReset(); // refills the dash
            Vector3 start = hero.transform.position;
            CheckTrue(name + " starts", dash ? hero.TryUseSignatureAbility() : hero.TryStartSlide(Vector3.back));
            float end = Time.time + 0.5f;
            while (Time.time < end)
            {
                yield return 0f;
                Vector3 pivot = rig.cameraPivot.position - hero.transform.position;
                pivot.y = 0f;
                lag = Mathf.Max(lag, pivot.magnitude);
                wide = Mathf.Max(wide, cam.fieldOfView);
            }
            Debug.Log($"[V10 CHECK] {name} moved {Vector3.Distance(start, hero.transform.position):F2} m from {start}");
            Check(name + " lets the hero pull ahead", lag, dash ? rig.dashLagMetres : rig.slideLagMetres, 0.05f);
            Check(name + " widens the view", wide, 56f + (dash ? rig.dashFovKick : rig.slideFovKick), 0.4f);
            Check(name + " never turns the aim", rig.Yaw, yaw, 0.001f);
            yield return 1.2f;
            Check(name + " camera catches up", rig.SpeedKick, 0f, 0.001f);
        }

        /// <summary>Walking into the other year starts the edge shiver once, and it ends by itself. Reduced motion keeps it off.</summary>
        private static IEnumerable<float> Crossing(DeadlockHeroController hero)
        {
            var seam = UnityEngine.Object.FindAnyObjectByType<BranchTimeSeam>();
            CheckTrue("the seam between the years is in the scene", seam != null && seam.shiver != null);
            var past = new Vector3(-5f, 0.05f, 0f);
            var now = new Vector3(2f, 0.05f, 0f);
            foreach (bool reduced in new[] { false, true })
            {
                BranchPlayerSettings.ReducedCameraMotion = reduced;
                hero.TeleportTo(past, Quaternion.identity);
                yield return 1.2f;
                Check("no shiver while standing in 1896", seam.shiver.weight, 0f, 0f);
                hero.TeleportTo(now, Quaternion.identity);
                float peak = 0f, end = Time.time + 1.2f;
                while (Time.time < end)
                {
                    yield return 0f;
                    peak = Mathf.Max(peak, seam.shiver.weight);
                }
                Check(reduced ? "reduced motion keeps the shiver off" : "crossing starts the shiver", peak, reduced ? 0f : 1f, reduced ? 0f : 0.1f);
                Check("the shiver ends by itself", seam.shiver.weight, 0f, 0.001f);
            }
            BranchPlayerSettings.ReducedCameraMotion = false;
        }

        /// <summary>Turns the hero in tight places, from both shoulders: the camera must never sit in or behind a wall.</summary>
        private static IEnumerable<float> Walls(DeadlockHeroController hero, DeadlockCameraRig rig, Camera cam)
        {
            int mask = DeadlockCameraRig.BuildCameraCollisionMask();
            foreach (bool right in new[] { true, false })
            {
                rig.SetShoulder(right, bypassCooldown: true);
                int bad = 0, seen = 0;
                foreach (var v in Views)
                {
                    hero.TeleportTo(v.at + Vector3.up * 0.05f, Quaternion.identity);
                    for (int yaw = 0; yaw < 360; yaw += 45)
                    {
                        rig.SetYawPitch(yaw, 4f);
                        yield return 0.5f;
                        seen++;
                        Vector3 eye = cam.transform.position;
                        if (Physics.CheckSphere(eye, 0.06f, mask, QueryTriggerInteraction.Ignore) ||
                            Physics.Linecast(hero.transform.position + Vector3.up * 1.0f, eye, mask, QueryTriggerInteraction.Ignore))
                        {
                            bad++;
                            Debug.Log($"[V10 CHECK] camera in a wall: {v.id}, yaw {yaw}, eye {eye}");
                        }
                    }
                }
                Check($"cameras in walls from the {(right ? "right" : "left")} shoulder, of {seen}", bad, 0f, 0f);
            }
            rig.SetShoulder(true, bypassCooldown: true);
            yield return 0.5f;
        }

        /// <summary>The light a hero gets where they stand: a real number, and never near black.</summary>
        private static void HeroIsLit(DeadlockHeroController hero, string id)
        {
            LightProbes.GetInterpolatedProbe(hero.transform.position + Vector3.up * 0.7f, null, out SphericalHarmonicsL2 sh);
            var from = new[] { Vector3.up, Vector3.left, Vector3.right, Vector3.forward, Vector3.back };
            var light = new Color[from.Length];
            sh.Evaluate(from, light);
            float least = float.MaxValue, most = 0f;
            foreach (Color c in light)
            {
                least = float.IsNaN(c.grayscale) ? float.NaN : Mathf.Min(least, c.grayscale);
                most = Mathf.Max(most, c.grayscale);
            }
            Debug.Log($"[V10 CHECK] hero light at {id}: {least:F2} to {most:F2}");
            CheckTrue($"hero is lit at {id}", least > 0.02f && most > 0.15f && most < 20f);
        }

        /// <summary>Takes the same picture with and without the visibility table. They must match, or something visible was left out.</summary>
        private static void NothingMissing(Camera cam, string id)
        {
            var table = UnityEngine.Object.FindAnyObjectByType<BranchVisibility>();
            var small = new RenderTexture(480, 270, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            Color32[] Take(bool everything)
            {
                table.hideNothing = everything;
                table.Redraw(cam.transform.position);
                RenderTexture before = cam.targetTexture;
                cam.targetTexture = small;
                var request = new RenderPipeline.StandardRequest { destination = small };
                RenderPipeline.SubmitRenderRequest(cam, request);
                RenderTexture.active = small;
                var p = new Texture2D(480, 270, TextureFormat.RGB24, false);
                p.ReadPixels(new Rect(0, 0, 480, 270), 0, 0);
                RenderTexture.active = null;
                cam.targetTexture = before;
                Color32[] c = p.GetPixels32();
                UnityEngine.Object.Destroy(p);
                return c;
            }
            Take(true); // the first request after a jump may still hold old data
            Color32[] all = Take(true), some = Take(false);
            float middle = table.middle, far = table.far;
            table.middle = table.far = 9999f;
            Color32[] full = Take(false);
            table.middle = middle;
            table.far = far;
            Take(false);
            Debug.Log($"[V10 CHECK] detail levels change {Different(full, some):F2} percent of {id}");
            UnityEngine.Object.Destroy(small);
            Check($"parts missing from {id}, percent of the picture", Different(all, some), 0f, 0.2f);
            Check($"largest missing chunk in {id}, percent of one block", Chunk(all, some, 480), 0f, 50f);
        }

        /// <summary>A player sees a chunk vanish, not single pixels. Returns the worst block of 8 by 8 pixels, in percent that differs.</summary>
        private static float Chunk(Color32[] a, Color32[] b, int width)
        {
            const int Side = 8;
            var off = new int[(width / Side + 1) * (a.Length / width / Side + 1)];
            int worst = 0;
            Vector2Int at = default;
            for (int i = 0; i < a.Length; i++)
                if (Differs(a[i], b[i]))
                {
                    int block = i / width / Side * (width / Side + 1) + i % width / Side;
                    if (++off[block] <= worst)
                        continue;
                    worst = off[block];
                    at = new Vector2Int(i % width, i / width);
                }
            if (worst > 0)
                Debug.Log($"[V10 CHECK] worst block has {worst} pixels off near x {at.x}, y {at.y} from the bottom left");
            return worst * 100f / (Side * Side);
        }

        private static bool Differs(Color32 a, Color32 b) => Mathf.Abs(a.r - b.r) + Mathf.Abs(a.g - b.g) + Mathf.Abs(a.b - b.b) > 36;

        /// <summary>Share of the pixels that clearly differ between two pictures, in percent.</summary>
        private static float Different(Color32[] a, Color32[] b)
        {
            int off = 0;
            for (int i = 0; i < a.Length; i++)
                if (Differs(a[i], b[i]))
                    off++;
            return off * 100f / a.Length;
        }

        private static void Shoot(Camera cam, string id)
        {
            NothingMissing(cam, id);
            long count = Triangles(cam);
            if (count > s_Heaviest.count)
                s_Heaviest = (id, count);
            Check($"thousand triangles in view, {id}", count / 1000f, 0f, 250f);
            var target = new RenderTexture(1600, 900, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            RenderTexture before = cam.targetTexture;
            cam.targetTexture = target;
            var request = new RenderPipeline.StandardRequest { destination = target };
            if (RenderPipeline.SupportsRenderRequest(cam, request))
                RenderPipeline.SubmitRenderRequest(cam, request);
            else
                cam.Render();
            RenderTexture.active = target;
            var picture = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
            picture.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
            picture.Apply();
            RenderTexture.active = null;
            cam.targetTexture = before;
            File.WriteAllBytes($"{Out}/{id}.jpg", picture.EncodeToJPG(90));
            UnityEngine.Object.Destroy(picture);
            UnityEngine.Object.Destroy(target);
            Debug.Log($"[V10 VIEW] {id}, {count} triangles in view, {Triangles(cam, true)} at full detail");
        }

        /// <summary>Triangles of every renderer the camera can see, at the detail level that the visibility table sets. Near models count in full.</summary>
        private static long Triangles(Camera cam, bool fullDetail = false)
        {
            Plane[] planes = GeometryUtility.CalculateFrustumPlanes(cam);
            long sum = 0;
            foreach (Renderer r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            {
                if (r.name.EndsWith("_LOD1") || r.name.EndsWith("_LOD2") || !r.enabled || r.forceRenderingOff || !GeometryUtility.TestPlanesAABB(planes, r.bounds))
                    continue;
                Mesh mesh = r is SkinnedMeshRenderer skin ? skin.sharedMesh : r.TryGetComponent(out MeshFilter f) ? f.sharedMesh : null;
                if (mesh == null)
                    continue;
                int level = fullDetail ? 0 : r.forceMeshLod;
                for (int i = 0; i < mesh.subMeshCount; i++)
                    sum += (mesh.lodCount > 1 ? mesh.GetLod(i, Mathf.Max(level, 0)).indexCount : mesh.GetIndexCount(i)) / 3;
            }
            return sum;
        }

        /// <summary>Overlay HUDs are not in a camera picture, so they are hung in front of the camera for one frame.</summary>
        private static void ShootWithHud(Camera cam, string id)
        {
            var moved = new List<Canvas>();
            foreach (Canvas c in UnityEngine.Object.FindObjectsByType<Canvas>(FindObjectsInactive.Exclude))
            {
                if (!c.isRootCanvas || c.renderMode != RenderMode.ScreenSpaceOverlay)
                    continue;
                c.renderMode = RenderMode.ScreenSpaceCamera;
                c.worldCamera = cam;
                c.planeDistance = 0.2f;
                moved.Add(c);
            }
            Canvas.ForceUpdateCanvases();
            Shoot(cam, id);
            foreach (Canvas c in moved)
                c.renderMode = RenderMode.ScreenSpaceOverlay;
        }
    }
}

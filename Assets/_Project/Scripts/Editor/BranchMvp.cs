using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Branch.Gameplay;
using Branch.Rendering;
using Kalyeah;
using Kalyeah.Mvp;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;
using SplitterState = Kalyeah.SplitterState;

namespace Branch.Editor
{
    /// <summary>
    /// Puts the five against five into the finished map. The map itself, its light and its collision stay as BranchV10Corner made them.
    /// Command line: BranchMvp.Review:play takes pictures and plays rounds into Builds/Review, BranchMvp.BuildWeb makes the page.
    /// </summary>
    public static class BranchMvp
    {
        private const string Running = "BranchMvp.Running", Out = "Builds/Review", Own = "Assets/_Project/Characters/Mvp", Ui = "Assets/_Project/UI/Mvp", Prop = "Assets/_Project/Props/Splitter";
        private static readonly string[] Names = { "Narda", "Jumong", "Inggo", "Jopay", "Oriang" };

        private static T Need<T>(string path) where T : Object
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            return asset != null ? asset : throw new FileNotFoundException("Missing " + path);
        }

        private static Material Look(string name, string shader, Action<Material> set = null)
        {
            var s = Shader.Find(shader);
            if (s == null) throw new InvalidOperationException("No shader " + shader);
            var m = new Material(s) { name = name };
            set?.Invoke(m);
            string path = $"{Own}/{name}.mat";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        /// <summary>The mesh as the model file shows it: its turn and scale go into the points.</summary>
        private static Mesh Straight(MeshFilter f, int i)
        {
            var m = new Mesh { name = "Splitter_" + i };
            m.CombineMeshes(new[] { new CombineInstance { mesh = f.sharedMesh, transform = f.transform.localToWorldMatrix } }, true, true);
            AssetDatabase.DeleteAsset($"{Own}/{m.name}.asset");
            AssetDatabase.CreateAsset(m, $"{Own}/{m.name}.asset");
            Debug.Log($"[V10 MVP] {m.name}: {m.triangles.Length / 3} triangles, from {m.bounds.min} to {m.bounds.max}");
            return m;
        }

        [MenuItem("BRANCH/V10/Add five against five")]
        public static void Assemble()
        {
            AssetDatabase.Refresh();
            EditorSceneManager.OpenScene(BranchV10Corner.ScenePath);
            foreach (string gone in new[] { "Player_Hero_V10", "Spawn_Test", "Mvp" })
                if (GameObject.Find(gone) is GameObject g) Object.DestroyImmediate(g);
            GameObject systems = GameObject.Find("Branch_GameSystems");
            foreach (Component c in new Component[] { systems.GetComponent<BranchSkillCast>(), systems.GetComponent<BranchMobileHudOverlay>(), systems.GetComponent<BranchRoundManager>() })
                if (c != null) Object.DestroyImmediate(c);
            GameObjectUtility.RemoveMonoBehavioursWithMissingScript(systems); // the skills of the map test, whose script has no fixed id

            // the body that the camera follows
            var player = new GameObject("Player") { tag = "Player", layer = Mathf.Max(0, LayerMask.NameToLayer("Player")) };
            player.transform.position = new Vector3(0, .05f, -31);
            var body = player.AddComponent<CharacterController>();
            body.height = 1.30f;
            body.radius = 0.30f;
            body.center = new Vector3(0f, 0.65f, 0f);
            body.stepOffset = 0.32f;
            body.slopeLimit = 46f;
            body.skinWidth = 0.03f;
            body.minMoveDistance = 0f;
            var rig = player.AddComponent<DeadlockCameraRig>();
            rig.cinemachineCamera = Object.FindAnyObjectByType<Unity.Cinemachine.CinemachineCamera>();
            rig.thirdPersonFollow = rig.cinemachineCamera.GetComponent<Unity.Cinemachine.CinemachineThirdPersonFollow>();
            var hero = player.AddComponent<DeadlockHeroController>();
            hero.movesOnly = true;
            hero.signatureAbilityEnabled = false;
            hero.cameraRig = rig;
            rig.lockCursorOnPlay = false; // first a hero is picked
            rig.ConfigureCinemachine();
            var touch = player.AddComponent<BranchTouchInputRouter>();
            touch.cameraRig = rig;
            touch.heroController = hero;

            var mvp = new GameObject("Mvp");
            var game = mvp.AddComponent<MvpGame>();
            var hud = mvp.AddComponent<MvpHud>();
            game.player = hero;
            game.rig = rig;
            game.touch = touch;
            game.hud = hud;
            game.nav = Need<TextAsset>(BranchV10Corner.Root + "/Mvp/Branch.nav.bytes");
            game.heroes = Names.Select(n => new MvpGame.HeroArt
            {
                name = n, data = Need<TextAsset>($"{Own}/{n.ToLowerInvariant()}.bytes"), colour = Need<Texture2D>($"{Own}/T_{n.ToLowerInvariant()}_C.png"), relief = Need<Texture2D>($"{Own}/T_{n.ToLowerInvariant()}_N.png")
            }).ToArray();
            game.heroLook = Look("M_Mvp_Hero", "Kalyeah/Hero");
            game.blobLook = Look("M_Mvp_Blob", "Kalyeah/Blob");
            game.puffLook = Look("M_Mvp_Dust", "Kalyeah/Soft");
            game.trailLook = Look("M_Mvp_Trail", "Kalyeah/Soft", m => m.SetFloat("_Kind", 1));
            game.barrierLook = Look("M_Mvp_Barrier", "Kalyeah/Soft", m => { m.SetFloat("_Kind", 2); m.SetColor("_Color", new Color(.96f, .93f, .86f, .42f)); });
            game.stoneLook = Look("M_Mvp_Stone", "Universal Render Pipeline/Lit", m => { m.SetColor("_BaseColor", new Color(.62f, .58f, .53f)); m.SetFloat("_Smoothness", .15f); });
            game.splitterLook = Look("M_Mvp_Splitter", "Universal Render Pipeline/Lit", m =>
            {
                m.SetTexture("_BaseMap", Need<Texture2D>(Prop + "/T_Splitter_Albedo.png"));
                m.SetTexture("_BumpMap", Need<Texture2D>(Prop + "/T_Splitter_Normal.png"));
                m.EnableKeyword("_NORMALMAP");
                m.SetTexture("_EmissionMap", Need<Texture2D>(Prop + "/T_Splitter_Emission.png"));
                m.SetColor("_EmissionColor", Color.white * 1.24f);
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                m.EnableKeyword("_EMISSION");
                m.SetFloat("_Smoothness", .22f);
            });
            var parts = Need<GameObject>(Prop + "/SM_Prop_Splitter_Unity.fbx").GetComponentsInChildren<MeshFilter>(true).OrderByDescending(f => f.sharedMesh.triangles.Length).ToArray();
            game.splitterMeshes = parts.Select(Straight).ToArray();
            Debug.Log("[V10 MVP] Splitter: " + string.Join(", ", parts.Select(f => $"{f.name} {f.sharedMesh.triangles.Length / 3} triangles, size {f.sharedMesh.bounds.size}, turned {f.transform.rotation.eulerAngles}, scaled {f.transform.lossyScale}")));
            var ball = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            game.ball = ball.GetComponent<MeshFilter>().sharedMesh;
            Object.DestroyImmediate(ball);

            hud.game = game;
            hud.atlas = Need<Texture2D>(Ui + "/T_MvpHud.png");
            hud.map = Need<Texture2D>(Ui + "/T_MvpMinimap.png");
            hud.rects = Need<TextAsset>(Ui + "/MvpHud.json");
            hud.thin = Need<Font>(Ui + "/KalyeahHud500.ttf");
            hud.middle = Need<Font>(Ui + "/KalyeahHud600.ttf");
            hud.bold = Need<Font>(Ui + "/KalyeahHud700.ttf");
            hud.settings = systems.GetComponent<BranchSettingsPanel>();
            hud.settings.ownButton = false;
            hud.settings.font = hud.middle;
            EditorSceneManager.MarkSceneDirty(EditorSceneManager.GetActiveScene());
            EditorSceneManager.SaveOpenScenes();
            AssetDatabase.SaveAssets();
            Debug.Log("[V10 MVP] The five against five is in the scene");
        }

        public static void BuildWeb()
        {
            // phones read ASTC as it is. Without this every picture is unpacked in the phone's memory, eight times as large
            EditorUserBuildSettings.webGLBuildSubtarget = WebGLTextureSubtarget.ASTC;
            Assemble();
            BranchV10Corner.BuildWeb();
        }

        // ---- a played check with pictures

        private static IEnumerator<float> s_Script;
        private static double s_WakeAt;
        private static int s_Bad, s_Frame;

        public static void Review()
        {
            Assemble();
            SessionState.SetBool(Running, true);
            EditorApplication.EnterPlaymode();
        }

        [InitializeOnLoadMethod]
        private static void Resume()
        {
            if (!SessionState.GetBool(Running, false)) return;
            EditorApplication.playModeStateChanged += change =>
            {
                if (change != PlayModeStateChange.EnteredPlayMode) return;
                Directory.CreateDirectory(Out);
                s_Script = Steps();
                EditorApplication.update += Tick;
            };
        }

        private static void Tick()
        {
            if (Time.timeAsDouble < s_WakeAt || Time.frameCount == s_Frame) return; // the editor ticks many times in one picture of the game
            s_Frame = Time.frameCount;
            try { if (s_Script.MoveNext()) { s_WakeAt = Time.timeAsDouble + s_Script.Current; return; } }
            catch (Exception e) { Debug.LogException(e); s_Bad++; }
            EditorApplication.update -= Tick;
            SessionState.SetBool(Running, false);
            Debug.Log($"[V10 CHECK] finished, {s_Bad} failed");
            EditorApplication.Exit(s_Bad == 0 ? 0 : 1);
        }

        private static void Check(string what, bool ok, string found = "")
        {
            if (!ok) s_Bad++;
            Debug.Log($"[V10 CHECK] {(ok ? "ok  " : "FAIL")} {what} {found}");
        }

        private static IEnumerator<float> Steps()
        {
            Time.captureFramerate = 30;
            QualitySettings.SetQualityLevel(1, true); // the tier of the web page
            var errors = new List<string>();
            Application.logMessageReceived += (text, trace, type) => { if (type == LogType.Exception && trace.Contains("Kalyeah") || type == LogType.Error) errors.Add(text); }; // Unity's own search window throws now and then
            MvpGame game = MvpGame.Instance;
            MvpHud hud = game.hud;
            yield return .5f;
            Camera cam = Camera.main;
            Shoot(cam, "00_start", true);
            hud.Go(0, 7);
            yield return .5f;
            Shoot(cam, "01_buy", true);
            hud.ShowBuy(false);
            yield return 6f;
            Shoot(cam, "02_hud", true);
            foreach (float yaw in new[] { 90f, 205f })
            {
                game.rig.SetYawPitch(yaw, 2);
                yield return .3f;
                Shoot(cam, "02_hud_" + yaw, true);
                Vector3 at = game.Mine.Pos;
                Vector2 ahead = hud.OnMap(at + Quaternion.Euler(0, game.rig.Yaw, 0) * Vector3.forward * 10) - hud.OnMap(at);
                Check("the map turns, ahead is up " + yaw, Mathf.Abs(ahead.x) < 1 && ahead.y > 20, ahead.ToString());
            }
            Battle b = game.Battle;
            for (int i = 0; i < 10; i++)
                Check($"{game.NameOf(i)} {i} stands on the floor", Mathf.Abs(b.Fighters[i].Pos.y) < .4f && Mathf.Abs(b.Fighters[i].Head.y - b.Fighters[i].Pos.y - 1.1f) < .25f, $"at {b.Fighters[i].Pos}, head {b.Fighters[i].Head.y:F2}");

            // the five beside each other, seen from the front, the back and near by
            var brain = cam.GetComponent<Unity.Cinemachine.CinemachineBrain>();
            brain.enabled = false;
            for (int i = 0; i < 10; i++)
            {
                FighterState f = b.Fighters[i];
                cam.transform.position = f.Pos + Battle.Look(f.Yaw, 0) * 1.9f + Vector3.up * .95f;
                cam.transform.LookAt(f.Pos + Vector3.up * .68f);
                cam.fieldOfView = 45;
                yield return .1f;
                if (i < 5 || i == 5) Shoot(cam, $"03_{game.NameOf(i)}{i}_front", false, 900, 1000);
                if (i > 4) continue;
                cam.transform.position = f.Pos - Battle.Look(f.Yaw + 30, 0) * 1.9f + Vector3.up * 1.0f;
                cam.transform.LookAt(f.Pos + Vector3.up * .68f);
                yield return .1f;
                Shoot(cam, $"03_{game.NameOf(i)}{i}_back", false, 900, 1000);
            }
            foreach (Vector2[] w in b.Nav.Barriers.Take(3))
            {
                Vector3 mid = new Vector3(w[0].x + w[1].x, 0, w[0].y + w[1].y) / 2;
                Vector3 from = mid + (new Vector3(0, 0, -5) - mid).normalized * 5;
                cam.transform.position = from + Vector3.up * 1.6f;
                cam.transform.LookAt(mid + Vector3.up);
                yield return .1f;
                Shoot(cam, $"04_barrier_{mid.x:F0}_{mid.z:F0}", false);
            }
            brain.enabled = true;

            // rounds play on. The player stands in for a teammate: a bot moves the body through the same buttons
            int rounds = 0, tags = 0, plants = 0, pulls = 0, shots = 0, hits = 0;
            bool plantShot = false, plantedShot = false, pullShot = false, watchShot = false, fightShot = false, slide = false, carried = false;
            var walked = new float[10];
            int shotsBefore = 0, tagsBefore = 0;
            game.Match.RoundEnded += (how, who) => { rounds++; Debug.Log($"[V10 MVP] round {game.Match.Round}: walked {string.Join(" ", walked.Select(w => w.ToString("F0")))} m, {shots - shotsBefore} stones, {tags - tagsBefore} eliminations"); Array.Clear(walked, 0, 10); shotsBefore = shots; tagsBefore = tags; Debug.Log($"[V10 MVP] round {game.Match.Round}: {how}, {(who == 0 ? "own team" : "other team")} wins, {game.Match.TimeLeft:F0}"); };
            game.Match.Eliminated += (who, by) => tags++;
            game.Match.SplitterChanged += () => { if (game.Match.Splitter == SplitterState.Planted) plants++; if (game.Match.Splitter == SplitterState.Pulled) pulls++; };
            b.Shot += i => shots++;
            b.StoneHit += (by, who, part, at) => { if (who >= 0) hits++; };
            var last = new Vector3[10];
            var still = new float[10];
            float longest = 0, lowest = 0;
            double began = EditorApplication.timeSinceStartup;
            int frames = 0;
            while (rounds < 4 && Time.time < 900)
            {
                yield return 0f;
                frames++;
                KalyeahMatch m = game.Match;
                if (m.Phase == MatchPhase.Buy && hud != null && m.TimeLeft < 20) hud.ShowBuy(false);
                for (int i = 0; i < 10; i++)
                {
                    FighterState f = b.Fighters[i];
                    lowest = Mathf.Min(lowest, f.Pos.y);
                    if (m.CanAct) walked[i] += f.Vel.magnitude * Time.deltaTime;
                    if (!m.Players[i].Alive || f.Move.sqrMagnitude < .2f || m.Worker == i || m.Phase == MatchPhase.Buy || i == game.Me) { still[i] = 0; last[i] = f.Pos; continue; }
                    if ((f.Pos - last[i]).sqrMagnitude > .09f) { last[i] = f.Pos; still[i] = 0; }
                    else
                    {
                        float was = still[i];
                        if ((still[i] += Time.deltaTime) > longest) longest = still[i];
                        if (was < 3 && still[i] >= 3) // what is in the way?
                            Debug.Log($"[V10 MVP] stuck in round {m.Round}: {i} at {f.Pos} wants {f.Move} has {f.Vel}, near: {string.Join(", ", Physics.OverlapSphere(f.Pos + Vector3.up * .65f, .75f).Where(c => c.transform.root.name != "Bot_" + i).Select(c => $"{c.name} ({LayerMask.LayerToName(c.gameObject.layer)})").Distinct().Take(6))}");
                    }
                }
                // the own hero walks with the nearest teammate and shoots at what that one sees
                if (m.Players[game.Me].Alive && m.CanAct) Follow(game);
                if (!fightShot && m.CanAct && m.Players[game.Me].Alive && Enumerable.Range(5, 5).Any(i => m.Players[i].Alive && InView(cam, b.Fighters[i], game))) { fightShot = true; Shoot(cam, "05_fight", true); }
                if (!carried && m.Splitter == SplitterState.Carried && m.Phase == MatchPhase.Action && m.Carrier != game.Me) { carried = true; foreach (float w in Near(cam, game, m.Carrier, "06_carried", true)) yield return w; }
                if (!plantShot && m.Worker >= 0 && m.Phase == MatchPhase.Action && m.Work > 1.5f) { plantShot = true; foreach (float w in Near(cam, game, m.Worker, "07_planting", false)) yield return w; }
                if (!plantedShot && m.Phase == MatchPhase.Planted && m.TimeLeft < 42) { plantedShot = true; Shoot(cam, "08_planted_hud", true); foreach (float w in At(cam, b.SplitterPos, "08_planted")) yield return w; }
                if (!pullShot && m.Worker >= 0 && m.Phase == MatchPhase.Planted && m.Work > 1.5f) { pullShot = true; foreach (float w in Near(cam, game, m.Worker, "09_pulling", false)) yield return w; }
                if (!watchShot && game.Watched != game.Me) { watchShot = true; yield return 1f; Shoot(cam, "10_watching", true); }
                if (!slide) for (int i = 1; i < 10; i++) if (game.IsSliding(i)) { slide = true; foreach (float w in Near(cam, game, i, "11_slide", false)) yield return w; break; }
            }
            Debug.Log($"[V10 MVP] {rounds} rounds, {tags} eliminations, {plants} planted, {pulls} pulled, {shots} stones, {hits} hits, longest standstill of a walking bot {longest:F1} s, lowest place {lowest:F2} m, {(EditorApplication.timeSinceStartup - began) * 1000 / Mathf.Max(1, frames):F0} ms a picture here");
            Check("rounds end", rounds >= 4, rounds.ToString());
            Check("heroes are eliminated", tags >= 8, tags.ToString());
            Check("the Splitter is planted", plants >= 1, plants.ToString());
            Check("no bot walks against a wall for long", longest < 4, $"{longest:F1} s");
            Check("nobody falls through the floor", lowest > -3.5f, $"{lowest:F2} m");
            Check("no error in the log", errors.Count == 0, string.Join(" | ", errors.Distinct().Take(4)));
        }

        private static bool InView(Camera cam, FighterState f, MvpGame game)
        {
            Vector3 v = cam.WorldToViewportPoint(f.Head);
            return v.z > 1 && v.z < 22 && v.x > .2f && v.x < .8f && v.y > .1f && v.y < .9f && !game.Blocked(cam.transform.position, f.Head, out _);
        }

        /// <summary>Plays the human through the HUD's own inputs: stick, look and fire.</summary>
        private static void Follow(MvpGame game)
        {
            Battle b = game.Battle;
            FighterState me = b.Fighters[game.Me];
            FighterState friend = Enumerable.Range(1, 4).Select(i => b.Fighters[i]).Where(f => game.Match.Players[f.Id].Alive).OrderBy(f => (f.Pos - me.Pos).sqrMagnitude).FirstOrDefault();
            FighterState enemy = Enumerable.Range(5, 5).Select(i => b.Fighters[i]).Where(f => game.Match.Players[f.Id].Alive && b.Sees(game.Me, f.Id)).OrderBy(f => (f.Pos - me.Pos).sqrMagnitude).FirstOrDefault();
            Vector3 look = enemy != null ? enemy.Head - me.Head + Vector3.down * .25f : me.Pos;
            if (enemy != null) game.rig.SetYawPitch(Mathf.Atan2(look.x, look.z) * Mathf.Rad2Deg, -Mathf.Atan2(look.y, new Vector2(look.x, look.z).magnitude) * Mathf.Rad2Deg);
            game.FireHeld = enemy != null;
            int from = b.Nav.Nearest(me.Pos), to = b.Nav.Nearest(friend != null ? friend.Pos : b.SplitterPos);
            Vector3 go = Vector3.zero;
            if (from >= 0 && to >= 0 && from != to && s_Way.Count == 0 | (s_Since += Time.deltaTime) > .6f) { s_Since = 0; s_Way.Clear(); b.Nav.Path(from, to, s_Way); }
            while (s_Way.Count > 0 && Flat(b.Nav.At[s_Way[0]] - me.Pos).magnitude < .7f) s_Way.RemoveAt(0);
            if (s_Way.Count > 2) go = Flat(b.Nav.At[s_Way[0]] - me.Pos).normalized;
            if (enemy == null && go != Vector3.zero) game.rig.SetYawPitch(Mathf.LerpAngle(game.rig.Yaw, Mathf.Atan2(go.x, go.z) * Mathf.Rad2Deg, .15f), 2);
            Vector3 stick = Quaternion.Euler(0, -game.rig.Yaw, 0) * go;
            game.touch.SetVirtualStickMove(new Vector2(stick.x, stick.z));
        }

        private static readonly List<int> s_Way = new List<int>();
        private static float s_Since;
        private static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0, v.z);

        private static IEnumerable<float> Near(Camera cam, MvpGame game, int i, string id, bool behind)
        {
            FighterState f = game.Battle.Fighters[i];
            return At(cam, f.Pos, id, f.Yaw + (behind ? 205 : 35));
        }

        private static IEnumerable<float> At(Camera cam, Vector3 at, string id, float side = 30)
        {
            var brain = cam.GetComponent<Unity.Cinemachine.CinemachineBrain>();
            brain.enabled = false;
            cam.transform.position = at + Battle.Look(side, 0) * 2f + Vector3.up * 1.15f;
            cam.transform.LookAt(at + Vector3.up * .5f);
            cam.fieldOfView = 45;
            yield return .04f;
            Shoot(cam, id, false, 1000, 900);
            brain.enabled = true;
            yield return .1f;
        }

        private static void Shoot(Camera cam, string id, bool withHud, int wide = 2400, int high = 1080)
        {
            var target = new RenderTexture(wide, high, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            RenderTexture before = cam.targetTexture;
            cam.targetTexture = target;
            var moved = new List<Canvas>();
            if (withHud)
                foreach (Canvas c in Object.FindObjectsByType<Canvas>(FindObjectsInactive.Exclude))
                {
                    if (!c.isRootCanvas || c.renderMode != RenderMode.ScreenSpaceOverlay) continue;
                    c.renderMode = RenderMode.ScreenSpaceCamera;
                    c.worldCamera = cam;
                    c.planeDistance = .2f;
                    c.scaleFactor = high / 1080f;
                    moved.Add(c);
                }
            foreach (MvpHud h in Object.FindObjectsByType<MvpHud>(FindObjectsInactive.Exclude)) if (h.game.Running) h.ShowNames(h.game.Match); // at the size of this picture
            Canvas.ForceUpdateCanvases();
            var request = new RenderPipeline.StandardRequest { destination = target };
            if (RenderPipeline.SupportsRenderRequest(cam, request)) RenderPipeline.SubmitRenderRequest(cam, request);
            else cam.Render();
            RenderTexture.active = target;
            var picture = new Texture2D(wide, high, TextureFormat.RGB24, false);
            picture.ReadPixels(new Rect(0, 0, wide, high), 0, 0);
            picture.Apply();
            RenderTexture.active = null;
            cam.targetTexture = before;
            foreach (Canvas c in moved) c.renderMode = RenderMode.ScreenSpaceOverlay;
            File.WriteAllBytes($"{Out}/{id}.jpg", picture.EncodeToJPG(93));
            Object.Destroy(picture);
            Object.Destroy(target);
            Debug.Log("[V10 VIEW] " + id);
        }
    }
}

using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace TurkuWorld.Editor
{
    [InitializeOnLoad]
    public static class ProjectSetup
    {
        const string Settings = "Assets/Turku/Settings/";
        const string WorldScene = "Assets/Turku/Scenes/TurkuWorld.unity";
        const string FirstOpenMarker = "UserSettings/TurkuWorld-first-open-v5.txt";
        static double importReadySince;

        static ProjectSetup()
        {
            if (!Application.isBatchMode) EditorApplication.update += InitializeProjectWhenReady;
        }

        static void InitializeProjectWhenReady()
        {
            if (EditorApplication.isCompiling || EditorApplication.isUpdating ||
                EditorApplication.isPlayingOrWillChangePlaymode)
            { importReadySince = 0; return; }
            if (File.Exists(FirstOpenMarker))
            { EditorApplication.update -= InitializeProjectWhenReady; return; }
            if (importReadySince == 0) importReadySince = EditorApplication.timeSinceStartup;
            // The scene may not have been registered yet when the first script reload finishes.
            if (!AssetDatabase.LoadAssetAtPath<SceneAsset>(WorldScene))
            {
                if (EditorApplication.timeSinceStartup - importReadySince > 60)
                {
                    EditorApplication.update -= InitializeProjectWhenReady;
                    Debug.LogError("Turku scene could not be imported: " + WorldScene +
                        ". Check the first red error in the Console. No map was generated or deleted.");
                }
                return;
            }
            EditorApplication.update -= InitializeProjectWhenReady;
            // Rendering setup must never prevent the saved scene from being opened.
            try { EnsurePipeline(); }
            catch (System.Exception error) { Debug.LogException(error); }
            OpenSavedWorld(false);
        }

        static bool HasUnsavedScenes()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
                if (SceneManager.GetSceneAt(i).isDirty) return true;
            return false;
        }

        static void OpenSavedWorld(bool askToSave)
        {
            var world = SceneManager.GetSceneByPath(WorldScene);
            if (!world.IsValid() || !world.isLoaded)
            {
                if (askToSave && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
                // Opening beside unsaved work keeps every edit intact. Clean saved/empty scenes
                // can be closed safely; their files remain on disk.
                var mode = !askToSave && HasUnsavedScenes() ? OpenSceneMode.Additive : OpenSceneMode.Single;
                world = EditorSceneManager.OpenScene(WorldScene, mode);
            }
            SceneManager.SetActiveScene(world);
            int meshCount = 0;
            foreach (var root in world.GetRootGameObjects())
            foreach (var filter in root.GetComponentsInChildren<MeshFilter>(true))
                if (filter.sharedMesh && filter.sharedMesh.vertexCount > 0) meshCount++;
            if (meshCount < 100)
            {
                Debug.LogError("Turku scene opened but only " + meshCount +
                    " mesh assets loaded. Check Console import errors. Expected the full saved city.");
                return;
            }
            Directory.CreateDirectory("UserSettings");
            File.WriteAllText(FirstOpenMarker, "Saved city loaded: " + meshCount + " mesh instances.\n");
            Debug.Log("Turku world opened: " + meshCount + " mesh instances. Buildings, streets and river are already in the scene.");
            EditorApplication.delayCall += FrameWorld;
        }

        [MenuItem("Turku/Frame whole map")]
        static void FrameWorld()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) return;
            var world = SceneManager.GetSceneByPath(WorldScene);
            if (!world.IsValid() || !world.isLoaded) return;
            var bounds = new Bounds();
            bool found = false;
            foreach (var root in world.GetRootGameObjects())
            foreach (var renderer in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!found) { bounds = renderer.bounds; found = true; }
                else bounds.Encapsulate(renderer.bounds);
            }
            if (!found) return;
            var view = SceneView.lastActiveSceneView;
            if (!view) view = EditorWindow.GetWindow<SceneView>();
            view.in2DMode = false;
            view.sceneLighting = true;
            // The map is roughly 2 km wide. The default origin view looks like an empty world.
            view.orthographic = true;
            view.LookAtDirect(bounds.center, Quaternion.Euler(70f, 0f, 0f), bounds.size.x * .6f);
            view.Frame(bounds, true);
            view.Focus();
            view.Repaint();
        }

        [MenuItem("Turku/Inspect/Marilyn at 22.00")]
        static void FrameMarilyn()
        {
            FramePlace(new Vector3(-15, 7, 632), 17);
            var lighting = Object.FindFirstObjectByType<TurkuLighting>();
            if (lighting) lighting.PreviewClubEvening();
            var nightlife = Object.FindFirstObjectByType<MarilynNightlife>();
            if (nightlife) nightlife.RefreshImmediate();
            SceneView.RepaintAll();
        }

        [MenuItem("Turku/Inspect/Kauppatori")]
        static void FrameMarket() { FramePlace(new Vector3(215,15,880),160); }
        [MenuItem("Turku/Inspect/Tori - Hansa and theatre facades")]
        static void FrameToriWest() { FramePlace(new Vector3(146,22,823),85); }
        [MenuItem("Turku/Inspect/Tori - KOP and Forum corner")]
        static void FrameToriCorner() { FramePlace(new Vector3(213,22,755),80); }
        [MenuItem("Turku/Inspect/Centrum covered corner")]
        static void FrameCentrum() { FramePlace(new Vector3(20,11,661),65); }
        [MenuItem("Turku/Inspect/AMK ICT-City and EduCity")]
        static void FrameCampus() { FramePlace(new Vector3(1840,30,545),180); }
        [MenuItem("Turku/Inspect/Wartsila CivilCity")]
        static void FrameOffice() { FramePlace(new Vector3(1925,30,456),85); }
        [MenuItem("Turku/Inspect/Library")]
        static void FrameLibrary() { FramePlace(new Vector3(486,12,752),95); }
        [MenuItem("Turku/Inspect/Library entrance steps")]
        static void FrameLibrarySteps() { FramePlace(new Vector3(435,4,741),13); }
        [MenuItem("Turku/Inspect/Wiklund")]
        static void FrameWiklund() { FramePlace(new Vector3(336,22,900),85); }
        [MenuItem("Turku/Inspect/Wiklund street-level frontage")]
        static void FrameWiklundGround() { FramePlace(new Vector3(337,9,875),38); }
        [MenuItem("Turku/Inspect/Bus stops - Kauppatori C3")]
        static void FrameBusStop() { FramePlace(new Vector3(221,8,722),18); }
        [MenuItem("Turku/Inspect/Kupittaa station")]
        static void FrameStation() { FramePlace(new Vector3(1876,29,735),85); }
        [MenuItem("Turku/Inspect/St1 Kupittaankatu")]
        static void FrameFuel() { FramePlace(new Vector3(1166,22,186),35); }
        static void FramePlace(Vector3 center,float distance)
        {
            var view=SceneView.lastActiveSceneView;
            if (!view) view=EditorWindow.GetWindow<SceneView>();
            view.in2DMode=false; view.orthographic=false; view.sceneLighting=true;
            view.LookAtDirect(center,Quaternion.Euler(35,30,0),distance);
            view.Focus(); view.Repaint();
        }

        [MenuItem("Turku/Configure URP")]
        public static void EnsurePipeline()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling) return;
            if (!AssetDatabase.IsValidFolder("Assets/Turku/Settings"))
                AssetDatabase.CreateFolder("Assets/Turku", "Settings");
            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(Settings + "TurkuURP.asset");
            if (!pipeline)
            {
                var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(Settings + "TurkuRenderer.asset");
                if (!renderer)
                {
                    renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
                    AssetDatabase.CreateAsset(renderer, Settings + "TurkuRenderer.asset");
                }
                pipeline = UniversalRenderPipelineAsset.Create(renderer);
                pipeline.name = "TurkuURP";
                pipeline.renderScale = 1;
                pipeline.msaaSampleCount = 2;
                pipeline.shadowDistance = 110;
                pipeline.supportsHDR = false;
                pipeline.supportsCameraDepthTexture = false;
                pipeline.supportsCameraOpaqueTexture = false;
                pipeline.useSRPBatcher = true;
                AssetDatabase.CreateAsset(pipeline, Settings + "TurkuURP.asset");
            }
            if (GraphicsSettings.defaultRenderPipeline != pipeline) GraphicsSettings.defaultRenderPipeline = pipeline;
            if (QualitySettings.renderPipeline != pipeline) QualitySettings.renderPipeline = pipeline;
            QualitySettings.vSyncCount = 1;
            AssetDatabase.SaveAssets();
        }

        [MenuItem("Turku/Open playable world")]
        static void OpenWorld()
        {
            try { EnsurePipeline(); }
            catch (System.Exception error) { Debug.LogException(error); }
            OpenSavedWorld(true);
        }

        [MenuItem("Turku/Save editable copy")]
        static void SaveCopy()
        {
            string path = EditorUtility.SaveFilePanelInProject("Save your working scene", "TurkuWorld_Manual", "unity", "Keep the delivered scene as the generated baseline.");
            if (!string.IsNullOrEmpty(path)) EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene(), path, true);
        }

        [MenuItem("Turku/Validate scene references and collision")]
        public static void ValidateScene()
        {
            EnsurePipeline();
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            int errors = 0;
            foreach (var root in scene.GetRootGameObjects())
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                if (GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(t.gameObject) > 0) { Debug.LogError("Missing script: " + t.name, t); errors++; }
                var mf = t.GetComponent<MeshFilter>();
                if (mf && !mf.sharedMesh) { Debug.LogError("Missing mesh: " + t.name, t); errors++; }
                var mc = t.GetComponent<MeshCollider>();
                if (mc && !mc.sharedMesh) { Debug.LogError("Missing collision mesh: " + t.name, t); errors++; }
                var mr = t.GetComponent<MeshRenderer>();
                if (mr) foreach (var mat in mr.sharedMaterials)
                    if (!mat || !mat.shader || !mat.shader.isSupported) { Debug.LogError("Missing/unsupported material: " + t.name, t); errors++; }
            }
            Physics.SyncTransforms();
            var player = Object.FindFirstObjectByType<ExplorerController>();
            if (!player || !Physics.Raycast(player.transform.position + Vector3.up * 2, Vector3.down, 12)) { Debug.LogError("No ground below player spawn"); errors++; }
            Debug.Log("Turku reference/collision validation completed. Errors: " + errors + ". Walk and bridge traversal still require Play Mode.");
        }

        // Optional automated invocation with an installed and licensed editor:
        // Unity -batchmode -projectPath <path> -executeMethod TurkuWorld.Editor.ProjectSetup.BatchValidate -quit -logFile unity-validation.log
        public static void BatchValidate()
        {
            EnsurePipeline();
            EditorSceneManager.OpenScene(WorldScene);
            ValidateScene();
        }
    }
}

using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace TurkuWorld.Editor
{
    /// <summary>Run in the actual Editor after import. No result is claimed until run there.</summary>
    public static class SceneChecks
    {
        [MenuItem("Turku/Run loaded-scene checks")]
        public static void Run()
        {
            var results=new List<string>(); int errors=0;
            var player=Object.FindFirstObjectByType<ExplorerController>();
            var lighting=Object.FindFirstObjectByType<TurkuLighting>();
            var shore=Object.FindFirstObjectByType<ShoreRecovery>();
            Physics.SyncTransforms();
            if (!player) { results.Add("FAIL: player missing in loaded scene"); errors++; }
            else
            {
                var capsule=player.GetComponent<CharacterController>();
                if (!player.enabled || !capsule || !capsule.enabled || !player.viewCamera || !player.viewCamera.enabled)
                { results.Add("FAIL: walking controller, capsule or player camera is disabled/missing"); errors++; }
                else results.Add("PASS: walking controller, CharacterController and player camera enabled");
                if (player.sprintSpeed < 20f)
                { results.Add("FAIL: Shift super speed is not configured in this scene"); errors++; }
                else results.Add("PASS: saved Shift speed: "+player.sprintSpeed+" m/s");
                var avatar=player.GetComponentInChildren<StudentAvatar>();
                if (!avatar || !avatar.enabled || !avatar.hips || !avatar.torso || !avatar.head ||
                    !avatar.leftUpperArm || !avatar.rightUpperArm || !avatar.leftForearm ||
                    !avatar.rightForearm || !avatar.leftThigh || !avatar.rightThigh ||
                    !avatar.leftShin || !avatar.rightShin || !avatar.headRenderer)
                { results.Add("FAIL: student character or animation joints missing"); errors++; }
                else
                {
                    var meshes=avatar.GetComponentsInChildren<MeshFilter>();
                    bool valid=meshes.Length==11;
                    foreach (var mesh in meshes)
                        valid &= mesh.sharedMesh && mesh.GetComponent<MeshRenderer>() && !mesh.gameObject.isStatic;
                    if (!valid) { results.Add("FAIL: student mesh missing or marked static"); errors++; }
                    else results.Add("PASS: student has 11 movable mesh parts and assigned animation joints");
                }
                if (!Application.isPlaying && !player.thirdPerson)
                { results.Add("FAIL: saved player is not set to third person"); errors++; }
                else results.Add("PASS: player camera mode configured");
                Vector3 from=player.spawnPosition+Vector3.up*6;
                if (Physics.Raycast(from,Vector3.down,out RaycastHit hit,10))
                    results.Add("PASS: PhysX ground ray below player spawn: "+hit.collider.name);
                else { results.Add("FAIL: no PhysX ground below player spawn"); errors++; }
            }
            if (!lighting || !lighting.streetlightPositions || !lighting.celestialLight || !lighting.skyMaterial)
            { results.Add("FAIL: lighting references missing"); errors++; }
            else results.Add("PASS: lighting, lamp data and sky references assigned");
            if (!shore || !shore.shoreData)
            { results.Add("FAIL: shore recovery and bank samples missing"); errors++; }
            else results.Add("PASS: shore recovery component and offline bank data assigned");
            foreach (string path in new[]{"Assets/Turku/Materials/TurkuSurface.shader","Assets/Turku/Materials/TurkuSky.shader"})
            {
                Shader shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
                if (!shader || ShaderUtil.ShaderHasError(shader)) { results.Add("FAIL: shader import errors: "+path); errors++; }
                else results.Add("PASS: no currently reported shader errors: "+path);
            }
            var colliders=Object.FindObjectsByType<MeshCollider>(FindObjectsSortMode.None);
            int bridges=0;
            foreach (var c in colliders)
            {
                if (!c.sharedMesh) { results.Add("FAIL: collider has no mesh: "+c.name); errors++; }
                if (c.name.StartsWith("Bridge_")) bridges++;
            }
            if (bridges<8) { results.Add("FAIL: expected eight bridge colliders, found "+bridges); errors++; }
            else results.Add("PASS: eight loaded bridge colliders");
            results.Add("Student animation, V/Alt/wheel camera controls, wall avoidance, walking, bridge entrances, roof inspection, N/F2 and target FPS still require Play Mode checks.");
            results.Insert(0,System.DateTime.UtcNow.ToString("o")+" | Loaded-scene checks: "+(errors==0?"PASS":"FAIL"));
            Directory.CreateDirectory("Documentation/Reports");
            File.WriteAllLines("Documentation/Reports/unity-local-checks.txt",results);
            if (errors==0) Debug.Log(string.Join("\n",results)); else Debug.LogError(string.Join("\n",results));
        }
    }
}

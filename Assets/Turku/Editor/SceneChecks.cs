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
            var nightlife=Object.FindFirstObjectByType<MarilynNightlife>();
            if (!nightlife || nightlife.clock!=lighting || !nightlife.playerCamera ||
                nightlife.guests.Length!=8 || nightlife.lightPositions.Length!=3)
            { results.Add("FAIL: Marilyn clock, camera, guest or light references missing"); errors++; }
            else
            {
                bool assigned=true;
                foreach (var guest in nightlife.guests) assigned &= guest != null;
                if (!assigned) { results.Add("FAIL: Marilyn guest transform missing"); errors++; }
                else results.Add("PASS: Marilyn has 8 assigned guests and 3 entrance lights");
            }
            // Actual C# clock fixtures run here in Unity, including both DST boundaries.
            var fixtures=new (string utc,string local,bool open)[] {
                ("2026-01-15T18:59:59Z","2026-01-15 20:59",false),
                ("2026-01-15T19:00:00Z","2026-01-15 21:00",true),
                ("2026-01-16T02:59:59Z","2026-01-16 04:59",true),
                ("2026-01-16T03:00:00Z","2026-01-16 05:00",false),
                ("2026-07-15T17:59:59Z","2026-07-15 20:59",false),
                ("2026-07-15T18:00:00Z","2026-07-15 21:00",true),
                ("2026-07-16T01:59:59Z","2026-07-16 04:59",true),
                ("2026-07-16T02:00:00Z","2026-07-16 05:00",false),
                ("2026-03-29T00:59:59Z","2026-03-29 02:59",true),
                ("2026-03-29T01:00:00Z","2026-03-29 04:00",true),
                ("2026-10-25T00:59:59Z","2026-10-25 03:59",true),
                ("2026-10-25T01:00:00Z","2026-10-25 03:00",true)
            };
            int clockErrors=0;
            foreach (var fixture in fixtures)
            {
                var utc=System.DateTime.Parse(fixture.utc,System.Globalization.CultureInfo.InvariantCulture,
                    System.Globalization.DateTimeStyles.AdjustToUniversal);
                if (TurkuClock.ToLocal(utc).ToString("yyyy-MM-dd HH:mm")!=fixture.local ||
                    TurkuClock.IsNightlifeOpen(utc)!=fixture.open ||
                    TurkuClock.ToLocal(TurkuClock.EveningUtc(utc)).Hour!=22)
                { results.Add("FAIL: Turku clock fixture "+fixture.utc); errors++; clockErrors++; }
            }
            if (clockErrors==0) results.Add("PASS: 12 Turku clock fixtures, opening/closing and summer/winter transitions");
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

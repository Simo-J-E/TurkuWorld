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
            var lighting=Object.FindFirstObjectByType<TurkuLighting>();
            Physics.SyncTransforms();
            if (!lighting || !lighting.streetlightPositions || !lighting.celestialLight || !lighting.skyMaterial)
            { results.Add("FAIL: lighting references missing"); errors++; }
            else results.Add("PASS: lighting, lamp data and sky references assigned");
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
            results.Add("Static city environment; no player or NPCs included.");
            results.Insert(0,System.DateTime.UtcNow.ToString("o")+" | Loaded-scene checks: "+(errors==0?"PASS":"FAIL"));
            Directory.CreateDirectory("Documentation/Reports");
            File.WriteAllLines("Documentation/Reports/unity-local-checks.txt",results);
            if (errors==0) Debug.Log(string.Join("\n",results)); else Debug.LogError(string.Join("\n",results));
        }
    }
}

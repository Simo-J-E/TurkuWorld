using System;
using System.Collections.Generic;
using System.Globalization;
using CosineKitty;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;

namespace TurkuWorld
{
    /// <summary>UTC ephemeris at Turku. All city meshes are already saved in the scene.</summary>
    [ExecuteAlways]
    public sealed class TurkuLighting : MonoBehaviour
    {
        public Light celestialLight;
        public Camera playerCamera;
        public TextAsset streetlightPositions;
        public Material skyMaterial;
        public double latitude = 60.45;
        public double longitude = 22.277;
        [Tooltip("True north in the registered map, clockwise from Unity +Z.")]
        public float gridNorthAngle = .3369295f;
        public bool useSystemUtc = true;
        public string utcDate = "2026-09-20T10:00:00Z";
        [Range(0,3600)] public float timeScale = 1;
        [Range(1,48)] public int maximumStreetLights = 24;
        [Range(8,30)] public float lampRange = 18;
        public DateTime CurrentUtc { get; private set; }
        public string ClockLabel => TurkuClock.ToLocal(CurrentUtc).ToString("yyyy-MM-dd HH:mm 'Turku'") + " | " +
            (useSystemUtc ? "Real time" : timeScale + "x simulation");
        public float SunAltitude { get; private set; }
        public float MoonIllumination { get; private set; }
        public int ActiveStreetLights { get; private set; }
        readonly List<Vector3> positions = new List<Vector3>();
        Light[] lights;
        int[] assigned;
        double lastTick, nextSkyTick, nextLampTick;
        float night;
        bool initialized;
        Material oldSky;
        Light oldSun;
        AmbientMode oldAmbientMode;
        Color oldAmbient, oldFog;
        float oldDensity;
        bool oldFogEnabled;
        CameraClearFlags oldClearFlags;
        static readonly int NightID = Shader.PropertyToID("_TurkuNight");
        static readonly int AmbientID = Shader.PropertyToID("_TurkuAmbient");
        static readonly int SunID = Shader.PropertyToID("_TurkuSunDirection");
        static readonly int MoonID = Shader.PropertyToID("_TurkuMoonDirection");

        void OnEnable()
        {
            oldSky = RenderSettings.skybox; oldSun = RenderSettings.sun;
            oldAmbientMode = RenderSettings.ambientMode; oldAmbient = RenderSettings.ambientLight;
            oldFog = RenderSettings.fogColor; oldDensity = RenderSettings.fogDensity;
            oldFogEnabled = RenderSettings.fog;
            if (playerCamera) oldClearFlags = playerCamera.clearFlags;
            ReadPositions(); ResetClock(); initialized = true;
            UpdateSky(); UpdateLamps(true);
        }
        void OnValidate()
        {
            maximumStreetLights = Mathf.Clamp(maximumStreetLights,1,48);
            latitude = Math.Max(-89.9,Math.Min(89.9,latitude));
            longitude = Math.Max(-180,Math.Min(180,longitude));
            nextSkyTick = nextLampTick = 0;
            // Do not create Unity objects from OnValidate's import thread.
            initialized = false;
        }
        void ResetClock()
        {
            if (!DateTime.TryParse(utcDate,CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal,out DateTime parsed))
                parsed = DateTime.UtcNow;
            CurrentUtc = useSystemUtc ? DateTime.UtcNow : parsed;
            lastTick = Time.realtimeSinceStartupAsDouble;
        }
        void ReadPositions()
        {
            positions.Clear();
            if (!streetlightPositions) return;
            foreach (string line in streetlightPositions.text.Split('\n'))
            {
                if (string.IsNullOrWhiteSpace(line) || line.StartsWith("#")) continue;
                string[] p = line.Trim().Split(',');
                if (p.Length >= 3 && float.TryParse(p[0],NumberStyles.Float,CultureInfo.InvariantCulture,out float x)
                    && float.TryParse(p[1],NumberStyles.Float,CultureInfo.InvariantCulture,out float y)
                    && float.TryParse(p[2],NumberStyles.Float,CultureInfo.InvariantCulture,out float z))
                    positions.Add(new Vector3(x,y,z));
            }
        }
        void Update()
        {
            if (!initialized) { ResetClock(); ReadPositions(); initialized = true; }
            double now = Time.realtimeSinceStartupAsDouble;
            double elapsed = Math.Min(1,Math.Max(0,now-lastTick)); lastTick = now;
            CurrentUtc = useSystemUtc ? DateTime.UtcNow : CurrentUtc.AddSeconds(elapsed*timeScale);
            if (Application.isPlaying)
            {
                var k = Keyboard.current;
                if (k?.nKey.wasPressedThisFrame == true) PreviewDayOrNight();
                if (k?.f2Key.wasPressedThisFrame == true) { useSystemUtc = true; ResetClock(); nextSkyTick = 0; }
                if (k?.rightBracketKey.wasPressedThisFrame == true) SetRate(timeScale < 60 ? 60 : 600);
                if (k?.leftBracketKey.wasPressedThisFrame == true) SetRate(timeScale > 60 ? 60 : 1);
            }
            if (now >= nextSkyTick) { UpdateSky(); nextSkyTick = now + .2; }
            if (now >= nextLampTick) { UpdateLamps(false); nextLampTick = now + .3; }
        }
        void SetRate(float rate) { useSystemUtc = false; timeScale = rate; }
        public void PreviewDayOrNight()
        {
            bool wantNight = SunAltitude > -3;
            // Select the minimum/maximum sun elevation on the SAME UTC date.
            // Summer nights therefore retain Turku's real northern twilight.
            DateTime best = CurrentUtc.Date; double score = wantNight ? double.MaxValue : double.MinValue;
            Observer observer = new Observer(latitude,longitude,20);
            for (int h=0;h<24;h++)
            {
                DateTime d = CurrentUtc.Date.AddHours(h); AstroTime t = new AstroTime(d);
                Equatorial eq = Astronomy.Equator(Body.Sun,t,observer,EquatorEpoch.OfDate,Aberration.Corrected);
                double alt = Astronomy.Horizon(t,observer,eq.ra,eq.dec,Refraction.Normal).altitude;
                if (wantNight ? alt < score : alt > score) { score = alt; best = d; }
            }
            useSystemUtc = false; timeScale = 1; CurrentUtc = best; UpdateSky(); UpdateLamps(true);
        }
        public void PreviewClubEvening()
        {
            if (CurrentUtc.Year < 1900) ResetClock();
            CurrentUtc = TurkuClock.EveningUtc(CurrentUtc);
            useSystemUtc = false; timeScale = 1;
            utcDate = CurrentUtc.ToString("o");
            lastTick = Time.realtimeSinceStartupAsDouble;
            UpdateSky(); UpdateLamps(true);
        }
        Vector3 Direction(Topocentric h)
        {
            double az = (h.azimuth+gridNorthAngle)*Math.PI/180, alt = h.altitude*Math.PI/180;
            return new Vector3((float)(Math.Cos(alt)*Math.Sin(az)),(float)Math.Sin(alt),(float)(Math.Cos(alt)*Math.Cos(az)));
        }
        void UpdateSky()
        {
            if (CurrentUtc.Year < 1900) ResetClock();
            AstroTime t = new AstroTime(CurrentUtc);
            Observer observer = new Observer(latitude,longitude,20);
            Equatorial se = Astronomy.Equator(Body.Sun,t,observer,EquatorEpoch.OfDate,Aberration.Corrected);
            Equatorial me = Astronomy.Equator(Body.Moon,t,observer,EquatorEpoch.OfDate,Aberration.Corrected);
            Topocentric sh = Astronomy.Horizon(t,observer,se.ra,se.dec,Refraction.Normal);
            Topocentric mh = Astronomy.Horizon(t,observer,me.ra,me.dec,Refraction.Normal);
            Vector3 sd=Direction(sh), md=Direction(mh);
            SunAltitude=(float)sh.altitude;
            MoonIllumination=(float)((1-Math.Cos(Astronomy.MoonPhase(t)*Math.PI/180))*.5);
            night=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(-7,3,SunAltitude));
            Shader.SetGlobalFloat(NightID,night);
            Shader.SetGlobalVector(SunID,new Vector4(sd.x,sd.y,sd.z,0));
            Shader.SetGlobalVector(MoonID,new Vector4(md.x,md.y,md.z,0));
            Color ambient=Color.Lerp(new Color(.34f,.39f,.45f),new Color(.025f,.035f,.06f),night);
            Shader.SetGlobalColor(AmbientID,ambient);
            if (celestialLight)
            {
                bool moonDominant=SunAltitude < -4;
                celestialLight.transform.rotation=Quaternion.LookRotation(-(moonDominant ? md : sd),Vector3.up);
                celestialLight.color=moonDominant ? new Color(.61f,.72f,1) : Color.Lerp(new Color(1,.59f,.34f),new Color(1,.96f,.87f),Mathf.InverseLerp(0,18,SunAltitude));
                celestialLight.intensity=moonDominant ? .16f*MoonIllumination*Mathf.Clamp01((float)mh.altitude/10) : 1.25f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(-4,16,SunAltitude));
                RenderSettings.sun=celestialLight;
            }
            RenderSettings.ambientMode=AmbientMode.Flat; RenderSettings.ambientLight=ambient;
            RenderSettings.fog=true; RenderSettings.fogMode=FogMode.ExponentialSquared;
            RenderSettings.fogDensity=.00105f;
            RenderSettings.fogColor=Color.Lerp(new Color(.57f,.67f,.73f),new Color(.018f,.026f,.047f),night);
            if (skyMaterial) RenderSettings.skybox=skyMaterial;
            if (playerCamera) { playerCamera.clearFlags=CameraClearFlags.Skybox; playerCamera.backgroundColor=RenderSettings.fogColor; }
        }
        void UpdateLamps(bool instant)
        {
            if (lights == null || lights.Length != maximumStreetLights)
            {
                ReleaseLights(); lights=new Light[maximumStreetLights]; assigned=new int[maximumStreetLights];
                for (int i=0;i<lights.Length;i++)
                {
                    var go=new GameObject("Streetlight pool "+i) { hideFlags=HideFlags.HideAndDontSave };
                    go.transform.SetParent(transform,false); var lamp=go.AddComponent<Light>();
                    lamp.type=LightType.Point; lamp.shadows=LightShadows.None;
                    lamp.color=new Color(1,.79f,.48f); lamp.renderMode=LightRenderMode.ForcePixel;
                    lamp.range=lampRange; lamp.bounceIntensity=0; lamp.enabled=false; lights[i]=lamp; assigned[i]=-1;
                }
            }
            Vector3 focus=playerCamera ? playerCamera.transform.position : transform.position;
#if UNITY_EDITOR
            if (!Application.isPlaying && UnityEditor.SceneView.lastActiveSceneView)
                focus=UnityEditor.SceneView.lastActiveSceneView.pivot;
#endif
            // Greedy nearest selection, allocation-free. 479 positions x 24 slots every 0.3 s.
            ActiveStreetLights=0;
            for (int slot=0;slot<lights.Length;slot++)
            {
                int best=-1; float distance=120*120;
                for (int j=0;j<positions.Count;j++)
                {
                    bool used=false;
                    for (int k=0;k<slot;k++) if (assigned[k]==j) { used=true; break; }
                    if (used) continue;
                    float d=(positions[j]-focus).sqrMagnitude;
                    if (d<distance) { distance=d; best=j; }
                }
                assigned[slot]=best; Light lamp=lights[slot];
                lamp.enabled=best>=0 && night>.02f;
                if (best<0) continue;
                lamp.transform.position=positions[best] + Vector3.down * 0.65f; lamp.range=lampRange;
                // Fade the far pool edge; lamp heads elsewhere still glow without costly lights.
                lamp.intensity=16f*night*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(95,165,Mathf.Sqrt(distance))));
                if (lamp.enabled) ActiveStreetLights++;
            }
        }
        void ReleaseLights()
        {
            if (lights==null) return;
            foreach (Light lamp in lights)
            {
                if (!lamp) continue;
                if (Application.isPlaying) Destroy(lamp.gameObject); else DestroyImmediate(lamp.gameObject);
            }
            lights=null;
        }
        void OnDisable()
        {
            ReleaseLights(); RenderSettings.skybox=oldSky; RenderSettings.sun=oldSun;
            RenderSettings.ambientMode=oldAmbientMode; RenderSettings.ambientLight=oldAmbient;
            RenderSettings.fogColor=oldFog; RenderSettings.fogDensity=oldDensity; RenderSettings.fog=oldFogEnabled;
            if (playerCamera) playerCamera.clearFlags=oldClearFlags;
            Shader.SetGlobalFloat(NightID,0); Shader.SetGlobalColor(AmbientID,new Color(.34f,.39f,.45f));
        }
    }
}

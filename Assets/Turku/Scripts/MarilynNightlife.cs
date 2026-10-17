using System;
using UnityEngine;

namespace TurkuWorld
{
    /// <summary>Small, distance-limited evening crowd and three shadowless entrance lights.</summary>
    [ExecuteAlways]
    public sealed class MarilynNightlife : MonoBehaviour
    {
        public TurkuLighting clock;
        public Camera playerCamera;
        public Transform[] guests = Array.Empty<Transform>();
        public Vector3[] lightPositions = Array.Empty<Vector3>();
        public Vector3 entrance;
        public float crowdDistance = 72f;
        public float lightDistance = 95f;
        Light[] lamps;
        Vector3[] guestPositions;
        Quaternion[] guestRotations;
        bool initialized, nearby;
        double nextCheck, nextPose;
        static readonly int GlowID = Shader.PropertyToID("_TurkuClubNight");

        void OnEnable() { initialized = false; nextCheck = nextPose = 0; }
        void OnValidate() { nextCheck = 0; }

        void Initialize()
        {
            ReleaseLights();
            guestPositions = new Vector3[guests.Length];
            guestRotations = new Quaternion[guests.Length];
            for (int i = 0; i < guests.Length; i++)
            {
                if (!guests[i]) continue;
                guestPositions[i] = guests[i].localPosition;
                guestRotations[i] = guests[i].localRotation;
            }
            lamps = new Light[Math.Min(3, lightPositions.Length)];
            for (int i = 0; i < lamps.Length; i++)
            {
                var go = new GameObject("Marilyn entrance light " + i) { hideFlags = HideFlags.HideAndDontSave };
                go.transform.SetParent(transform, false);
                go.transform.position = lightPositions[i];
                Light lamp = go.AddComponent<Light>();
                lamp.type = LightType.Point;
                lamp.shadows = LightShadows.None;
                lamp.range = i == 2 ? 5.5f : 8f;
                lamp.color = i == 0 ? new Color(1, .12f, .42f) :
                    i == 1 ? new Color(.12f, .52f, 1) : new Color(1, .67f, .32f);
                lamp.bounceIntensity = 0;
                lamp.renderMode = LightRenderMode.ForcePixel;
                lamp.enabled = false;
                lamps[i] = lamp;
            }
            initialized = true;
        }

        Vector3 Focus()
        {
#if UNITY_EDITOR
            if (!Application.isPlaying && UnityEditor.SceneView.lastActiveSceneView)
                return UnityEditor.SceneView.lastActiveSceneView.pivot;
#endif
            return playerCamera ? playerCamera.transform.position : entrance;
        }

        public void RefreshImmediate()
        {
            if (!initialized) Initialize();
            DateTime utc = clock && clock.CurrentUtc.Year >= 1900 ? clock.CurrentUtc : DateTime.UtcNow;
            bool open = TurkuClock.IsNightlifeOpen(utc);
            Shader.SetGlobalFloat(GlowID, open ? 1 : 0);
            float distance = (Focus() - entrance).sqrMagnitude;
            nearby = open && distance < crowdDistance * crowdDistance;
            for (int i = 0; i < guests.Length; i++)
                if (guests[i] && guests[i].gameObject.activeSelf != nearby)
                    guests[i].gameObject.SetActive(nearby);
            for (int i = 0; i < lamps.Length; i++)
            {
                lamps[i].enabled = open && distance < lightDistance * lightDistance;
                lamps[i].intensity = i == 2 ? 11 : 18;
            }
        }

        void Update()
        {
            double now = Time.realtimeSinceStartupAsDouble;
            if (!initialized || now >= nextCheck) { RefreshImmediate(); nextCheck = now + .25; }
            if (!Application.isPlaying || !nearby || now < nextPose) return;
            nextPose = now + .05;
            float t = (float)(now % 3600);
            for (int i = 0; i < guests.Length; i++)
            {
                if (!guests[i]) continue;
                float phase = t * (i % 3 == 1 ? 2.5f : 1.3f) + i * 1.7f;
                float sway = Mathf.Sin(phase);
                float bob = i % 3 == 1 ? (1 + Mathf.Sin(phase * 2)) * .025f : 0;
                guests[i].localPosition = guestPositions[i] + Vector3.up * bob;
                guests[i].localRotation = guestRotations[i] * Quaternion.Euler(0, sway * 5, sway * (i % 3 == 1 ? 3 : 1));
            }
        }

        void ReleaseLights()
        {
            if (lamps == null) return;
            foreach (Light lamp in lamps)
            {
                if (!lamp) continue;
                if (Application.isPlaying) Destroy(lamp.gameObject); else DestroyImmediate(lamp.gameObject);
            }
            lamps = null;
        }

        void OnDisable()
        {
            ReleaseLights();
            Shader.SetGlobalFloat(GlowID, 0);
            for (int i = 0; i < guests.Length; i++)
            {
                if (!guests[i]) continue;
                if (guestPositions != null && i < guestPositions.Length)
                {
                    guests[i].localPosition = guestPositions[i];
                    guests[i].localRotation = guestRotations[i];
                }
                guests[i].gameObject.SetActive(false);
            }
            initialized = false;
        }
    }
}

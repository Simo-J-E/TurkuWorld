using System;
using UnityEngine;

namespace TurkuWorld
{
    /// <summary>Offline river outline and sampled safe banks. No network access at runtime.</summary>
    public sealed class ShoreRecovery : MonoBehaviour
    {
        public TextAsset shoreData;
        public float waterLevel = .35f;
        [Serializable] public sealed class Ring { public Vector2[] points; }
        [Serializable] public sealed class Data { public Ring[] rings; public Vector3[] landings; }
        Data data;
        int[] order;
        float[] distances;

        void Awake()
        {
            if (!shoreData) return;
            data = JsonUtility.FromJson<Data>(shoreData.text);
            if (data?.landings == null) return;
            order = new int[data.landings.Length];
            distances = new float[order.Length];
        }

        public static bool Contains(Vector2[] polygon, Vector2 point)
        {
            bool inside = false;
            if (polygon == null || polygon.Length < 3) return false;
            for (int i = 0, j = polygon.Length - 1; i < polygon.Length; j = i++)
            {
                Vector2 a = polygon[i], b = polygon[j];
                if ((a.y > point.y) != (b.y > point.y) &&
                    point.x < (b.x - a.x) * (point.y - a.y) / (b.y - a.y) + a.x)
                    inside = !inside;
            }
            return inside;
        }

        public bool IsWater(Vector3 point)
        {
            if (data?.rings == null || point.y > waterLevel - .1f) return false;
            // Even/odd includes holes such as islands, if the mapped river has them.
            bool inside = false;
            foreach (Ring ring in data.rings)
                if (Contains(ring.points, new Vector2(point.x, point.z))) inside = !inside;
            return inside;
        }

        public bool TryFindLanding(Vector3 position, CharacterController capsule, out Vector3 landing)
        {
            landing = position;
            if (!IsWater(position) || order == null || order.Length == 0) return false;
            for (int i = 0; i < order.Length; i++)
            {
                Vector3 delta = data.landings[i] - position;
                distances[i] = delta.x * delta.x + delta.z * delta.z;
                order[i] = i;
            }
            Array.Sort(distances, order);
            bool enabledBefore = capsule.enabled;
            capsule.enabled = false;
            try
            {
                // Recheck geometry at runtime, so manual building/prop edits cannot
                // cause a teleport into a wall. Choose the nearest usable bank sample.
                foreach (int index in order)
                {
                    Vector3 candidate = data.landings[index];
                    if (!Physics.Raycast(candidate + Vector3.up * 1.5f, Vector3.down,
                        out RaycastHit support, 3f, ~0, QueryTriggerInteraction.Ignore)) continue;
                    if (support.normal.y < .72f) continue;
                    candidate.y = support.point.y + .16f;
                    Vector3 center = candidate + capsule.center;
                    float half = Mathf.Max(0f, capsule.height * .5f - capsule.radius);
                    if (Physics.CheckCapsule(center - Vector3.up * half, center + Vector3.up * half,
                        capsule.radius + .025f, ~0, QueryTriggerInteraction.Ignore)) continue;
                    landing = candidate;
                    return true;
                }
            }
            finally { capsule.enabled = enabledBefore; }
            return false;
        }
    }
}

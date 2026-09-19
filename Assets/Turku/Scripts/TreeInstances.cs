using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEngine.Rendering;

namespace TurkuWorld
{
    [ExecuteAlways]
    public sealed class TreeInstances : MonoBehaviour
    {
        public TextAsset instances;
        public Mesh nearMesh;
        public Mesh farMesh;
        public Material material;
        public float farDistance = 220f;
        public float cullDistance = 900f;
        class Batch { public Matrix4x4[] matrices; public Bounds bounds; }
        readonly List<Batch> batches = new List<Batch>();
        readonly Plane[] planes = new Plane[6];

        void OnEnable()
        {
            Rebuild();
            RenderPipelineManager.beginCameraRendering += Draw;
        }
        void OnDisable() { RenderPipelineManager.beginCameraRendering -= Draw; }
        void OnValidate() { Rebuild(); }

        public void Rebuild()
        {
            batches.Clear();
            if (!instances) return;
            var cells = new Dictionary<Vector2Int, List<Matrix4x4>>();
            foreach (string line in instances.text.Split('\n'))
            {
                if (string.IsNullOrWhiteSpace(line) || line.StartsWith("#")) continue;
                string[] v = line.Trim().Split(',');
                if (v.Length != 5) continue;
                float[] n = new float[5];
                bool valid = true;
                for (int i = 0; i < 5; i++) valid &= float.TryParse(v[i], NumberStyles.Float, CultureInfo.InvariantCulture, out n[i]);
                if (!valid) continue;
                Vector3 p = new Vector3(n[0], n[1], n[2]);
                var key = new Vector2Int(Mathf.FloorToInt(p.x / 128), Mathf.FloorToInt(p.z / 128));
                if (!cells.TryGetValue(key, out var list)) { list = new List<Matrix4x4>(); cells.Add(key, list); }
                list.Add(Matrix4x4.TRS(p, Quaternion.Euler(0, n[4], 0), Vector3.one * n[3]));
            }
            foreach (var entry in cells)
            {
                for (int start = 0; start < entry.Value.Count; start += 1023)
                {
                    int count = Math.Min(1023, entry.Value.Count - start);
                    var matrices = entry.Value.GetRange(start, count).ToArray();
                    var bounds = new Bounds(matrices[0].GetColumn(3), Vector3.one * 32);
                    foreach (var m in matrices) bounds.Encapsulate(new Bounds(m.GetColumn(3), Vector3.one * 32));
                    batches.Add(new Batch { matrices = matrices, bounds = bounds });
                }
            }
        }

        void Draw(ScriptableRenderContext context, Camera camera)
        {
            if (!nearMesh || !farMesh || !material || camera.cameraType == CameraType.Preview) return;
            GeometryUtility.CalculateFrustumPlanes(camera, planes);
            foreach (var batch in batches)
            {
                if (!GeometryUtility.TestPlanesAABB(planes, batch.bounds)) continue;
                float distance = Vector3.Distance(camera.transform.position, batch.bounds.center);
                if (!camera.orthographic && distance > cullDistance) continue;
                var mesh = !camera.orthographic && distance < farDistance ? nearMesh : farMesh;
                if (SystemInfo.supportsInstancing)
                    Graphics.DrawMeshInstanced(mesh, 0, material, batch.matrices, batch.matrices.Length, null, camera.orthographic ? ShadowCastingMode.Off : ShadowCastingMode.On, true, gameObject.layer, camera);
                else
                    foreach (var matrix in batch.matrices) Graphics.DrawMesh(mesh, matrix, material, gameObject.layer, camera);
            }
        }
    }
}

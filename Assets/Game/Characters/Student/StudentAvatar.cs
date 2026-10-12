using UnityEngine;
using UnityEngine.Rendering;

namespace TurkuWorld
{
    /// <summary>Lightweight joint animation for the saved student meshes.</summary>
    [DefaultExecutionOrder(50)]
    public sealed class StudentAvatar : MonoBehaviour
    {
        public Transform hips;
        public Transform torso;
        public Transform head;
        public Transform leftUpperArm;
        public Transform rightUpperArm;
        public Transform leftForearm;
        public Transform rightForearm;
        public Transform leftThigh;
        public Transform rightThigh;
        public Transform leftShin;
        public Transform rightShin;
        public Renderer headRenderer;

        ExplorerController controller;
        Renderer[] renderers;
        Transform motionRoot;
        Vector3 previousPosition;
        Vector3 hipsRestPosition;
        float phase;
        float moving;
        float smoothedSpeed;

        void Awake()
        {
            controller = GetComponentInParent<ExplorerController>();
            motionRoot = controller ? controller.transform : transform;
            previousPosition = motionRoot.position;
            if (hips) hipsRestPosition = hips.localPosition;
            renderers = GetComponentsInChildren<Renderer>(true);
        }

        void OnEnable()
        {
            if (motionRoot) previousPosition = motionRoot.position;
        }

        void LateUpdate()
        {
            if (!motionRoot) return;
            float dt = Mathf.Min(Time.deltaTime, .05f);
            Vector3 delta = motionRoot.position - previousPosition;
            previousPosition = motionRoot.position;
            bool teleported = delta.sqrMagnitude > 9f;
            Vector3 localVelocity = motionRoot.InverseTransformDirection(delta / Mathf.Max(Time.deltaTime, .0001f));
            float speed = teleported ? 0 : new Vector2(localVelocity.x, localVelocity.z).magnitude;
            bool flying = controller && controller.IsFlying;
            bool grounded = !controller || controller.IsGrounded;
            float blend = 1 - Mathf.Exp(-14f * dt);
            smoothedSpeed = Mathf.Lerp(smoothedSpeed, flying ? 0 : speed, blend);
            moving = Mathf.Lerp(moving, grounded && smoothedSpeed > .1f ? 1 : 0, blend);
            if (teleported) { moving = 0; smoothedSpeed = 0; }
            float direction = localVelocity.z < -.1f ? -1 : 1;
            phase += Mathf.PI * 2 * Mathf.Lerp(1.15f, 2.5f, Mathf.Clamp01(smoothedSpeed / 8f)) * dt * moving * direction;
            phase = Mathf.Repeat(phase, Mathf.PI * 2);
            float gait = Mathf.Sin(phase);
            float stride = Mathf.Lerp(20f, 37f, Mathf.Clamp01(smoothedSpeed / 9f)) * moving;
            float airborne = grounded || flying ? 0 : 1;
            SetRotation(leftThigh, gait * stride - airborne * 12f, 0, 0);
            SetRotation(rightThigh, -gait * stride + airborne * 8f, 0, 0);
            SetRotation(leftShin, Mathf.Max(0, gait) * 42f * moving + airborne * 24f, 0, 0);
            SetRotation(rightShin, Mathf.Max(0, -gait) * 42f * moving + airborne * 35f, 0, 0);
            SetRotation(leftUpperArm, -gait * stride * .72f - airborne * 16f, 0, -7f);
            SetRotation(rightUpperArm, gait * stride * .72f - airborne * 16f, 0, 7f);
            SetRotation(leftForearm, -8f - Mathf.Abs(gait) * 13f * moving - airborne * 12f, 0, 0);
            SetRotation(rightForearm, -8f - Mathf.Abs(gait) * 13f * moving - airborne * 12f, 0, 0);
            float lean = Mathf.Clamp(localVelocity.x * -.7f, -5f, 5f) * moving;
            SetRotation(torso, moving * 3f, gait * 2f * moving, lean);
            SetRotation(head, -moving * 2f, -gait * 1.5f * moving, -lean * .45f);
            if (hips)
                hips.localPosition = hipsRestPosition + Vector3.up *
                    (-Mathf.Abs(gait) * .025f * moving + Mathf.Sin(Time.time * 1.7f) * .002f * (1 - moving));
            if (renderers == null) return;
            foreach (var renderer in renderers)
            {
                if (!renderer) continue;
                renderer.enabled = !controller || !controller.HideAvatar;
                bool hidden = controller && (controller.HideBodyForCamera ||
                    (renderer == headRenderer && controller.HideHeadForCamera));
                renderer.shadowCastingMode = hidden ? ShadowCastingMode.ShadowsOnly : ShadowCastingMode.On;
            }
        }

        static void SetRotation(Transform joint, float x, float y, float z)
        {
            if (joint) joint.localRotation = Quaternion.Euler(x, y, z);
        }

        void OnDisable()
        {
            if (renderers == null) return;
            foreach (var renderer in renderers)
            {
                if (!renderer) continue;
                renderer.enabled = true;
                renderer.shadowCastingMode = ShadowCastingMode.On;
            }
        }
    }
}

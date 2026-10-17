using UnityEngine;
using UnityEngine.InputSystem;

namespace TurkuWorld
{
    [RequireComponent(typeof(CharacterController))]
    public sealed class ExplorerController : MonoBehaviour
    {
        public Camera viewCamera;
        public Camera overheadCamera;
        public float walkSpeed = 4.5f;
        [Tooltip("Hold either Shift key for fast city exploration, in metres per second.")]
        public float sprintSpeed = 35f;
        public float flySpeed = 35f;
        public float mouseSensitivity = 2f;
        public float worldWidth = 2000f;
        public float worldDepth = 1100f;
        public Vector3 spawnPosition;
        [Header("Player camera")]
        public bool thirdPerson = true;
        [Range(1.4f, 6f)] public float thirdPersonDistance = 3.4f;
        public float cameraPivotHeight = 1.4f;
        public float firstPersonEyeHeight = 1.67f;
        public LayerMask cameraCollisionMask = Physics.DefaultRaycastLayers;
        CharacterController body;
        ShoreRecovery shoreRecovery;
        TurkuLighting clock;
        Vector3 verticalVelocity;
        Vector3 savedPosition;
        float pitch = 12f;
        float orbitYaw;
        float cameraDistance;
        readonly RaycastHit[] cameraHits = new RaycastHit[32];
        bool flying;
        bool overhead;
        bool showHelp;

        public bool IsFlying => flying;
        public bool IsGrounded => body && body.enabled && body.isGrounded;
        public bool HideAvatar => flying;
        public bool HideBodyForCamera => !overhead && thirdPerson && !flying && cameraDistance < .55f;
        public bool HideHeadForCamera => !overhead && (!thirdPerson || flying || cameraDistance < .85f);

        void Awake()
        {
            body = GetComponent<CharacterController>();
            shoreRecovery = FindFirstObjectByType<ShoreRecovery>();
            clock = FindFirstObjectByType<TurkuLighting>();
            if (!viewCamera) viewCamera = GetComponentInChildren<Camera>();
            if (spawnPosition == Vector3.zero) spawnPosition = transform.position;
            savedPosition = transform.position;
            cameraDistance = thirdPersonDistance;
            if (overheadCamera) overheadCamera.enabled = false;
            LockCursor(true);
            UpdateViewCamera(true);
        }

        void OnDisable() { LockCursor(false); }

        void OnApplicationFocus(bool hasFocus)
        {
            if (!hasFocus) LockCursor(false);
        }

        void Update()
        {
            var keyboard = Keyboard.current;
            var mouse = Mouse.current;
            if (keyboard?.escapeKey.wasPressedThisFrame == true) LockCursor(false);
            bool capturedThisFrame = mouse?.leftButton.wasPressedThisFrame == true &&
                !overhead && Cursor.lockState != CursorLockMode.Locked;
            if (capturedThisFrame && showHelp)
            {
                Vector2 point = mouse.position.ReadValue();
                capturedThisFrame = !new Rect(16, 16, 750, 210).Contains(new Vector2(point.x, Screen.height - point.y));
            }
            if (capturedThisFrame) LockCursor(true);
            if (keyboard?.f1Key.wasPressedThisFrame == true) { showHelp = !showHelp; LockCursor(!showHelp); }
            if (keyboard?.rKey.wasPressedThisFrame == true) Respawn();
            if (keyboard?.fKey.wasPressedThisFrame == true && !overhead) ToggleFly();
            if (keyboard?.mKey.wasPressedThisFrame == true && overheadCamera) ToggleOverhead();
            if (keyboard?.vKey.wasPressedThisFrame == true && !overhead && !flying)
            {
                thirdPerson = !thirdPerson;
                orbitYaw = 0;
                UpdateViewCamera(true);
            }
            if (overhead)
            {
                float minimum = worldDepth * .1f;
                // Wheel magnitudes differ between devices. Use direction for a bounded zoom step.
                float scroll = mouse != null ? mouse.scroll.ReadValue().y : 0f;
                float zoomStep = scroll == 0f ? 0f : Mathf.Sign(scroll) * 30f;
                overheadCamera.orthographicSize = Mathf.Clamp(overheadCamera.orthographicSize - zoomStep, minimum, worldDepth);
                return;
            }
            if (Cursor.lockState != CursorLockMode.Locked || !viewCamera) return;
            // The former mouse axes used a 0.1 multiplier. Keep the saved sensitivity compatible.
            // Mouse delta is already a per-frame displacement; do not multiply by deltaTime.
            Vector2 look = mouse != null && !capturedThisFrame ? mouse.delta.ReadValue() : Vector2.zero;
            bool orbit = thirdPerson && !flying &&
                (keyboard?.leftAltKey.isPressed == true || keyboard?.rightAltKey.isPressed == true);
            if (orbit) orbitYaw += look.x * mouseSensitivity * .1f;
            else
            {
                transform.Rotate(0, look.x * mouseSensitivity * .1f, 0);
                orbitYaw = Mathf.MoveTowardsAngle(orbitYaw, 0, Time.deltaTime * 240f);
            }
            pitch = Mathf.Clamp(pitch - look.y * mouseSensitivity * .1f,
                thirdPerson && !flying ? -35f : -88f, thirdPerson && !flying ? 70f : 88f);
            if (thirdPerson && !flying && mouse != null)
            {
                float wheel = mouse.scroll.ReadValue().y;
                if (wheel != 0) thirdPersonDistance = Mathf.Clamp(thirdPersonDistance - Mathf.Sign(wheel) * .30f, 1.4f, 6f);
            }
            // Flight uses this frame's look direction, not the previous LateUpdate camera.
            viewCamera.transform.rotation = transform.rotation * Quaternion.Euler(pitch, orbitYaw, 0);
            float x = (keyboard?.dKey.isPressed == true ? 1 : 0) - (keyboard?.aKey.isPressed == true ? 1 : 0);
            float z = (keyboard?.wKey.isPressed == true ? 1 : 0) - (keyboard?.sKey.isPressed == true ? 1 : 0);
            bool sprint = keyboard?.leftShiftKey.isPressed == true || keyboard?.rightShiftKey.isPressed == true;
            // Limit catch-up displacement after editor stalls and window focus changes.
            float dt = Mathf.Min(Time.deltaTime, .05f);
            if (flying)
            {
                Vector3 move = viewCamera.transform.right * x + viewCamera.transform.forward * z;
                move += Vector3.up * ((keyboard?.eKey.isPressed == true ? 1 : 0) - (keyboard?.qKey.isPressed == true ? 1 : 0));
                transform.position += Vector3.ClampMagnitude(move, 1) * flySpeed * (sprint ? 3f : 1f) * dt;
            }
            else
            {
                if (body.isGrounded && verticalVelocity.y < 0) verticalVelocity.y = -2f;
                if (body.isGrounded && verticalVelocity.y <= 0f && keyboard?.spaceKey.isPressed == true)
                    verticalVelocity.y = Mathf.Sqrt(2f * 20f * 1.15f);
                verticalVelocity.y = Mathf.Max(verticalVelocity.y - 20f * dt, -45f);
                Vector3 move = Vector3.ClampMagnitude(transform.right * x + transform.forward * z, 1);
                MoveWithCollisionSteps((move * (sprint ? sprintSpeed : walkSpeed) + verticalVelocity) * dt);
                if (shoreRecovery && shoreRecovery.TryFindLanding(transform.position, body, out Vector3 shore))
                    Teleport(shore);
                else if (transform.position.y < -8f) Respawn();
            }
        }

        void LateUpdate()
        {
            UpdateViewCamera(false);
        }

        void UpdateViewCamera(bool snap)
        {
            if (!viewCamera || overhead) return;
            if (!thirdPerson || flying)
            {
                viewCamera.transform.localPosition = new Vector3(0, firstPersonEyeHeight, .035f);
                viewCamera.transform.localRotation = Quaternion.Euler(pitch, 0, 0);
                return;
            }
            Quaternion rotation = transform.rotation * Quaternion.Euler(pitch, orbitYaw, 0);
            Vector3 pivot = transform.position + Vector3.up * cameraPivotHeight;
            Vector3 offset = rotation * new Vector3(.30f, .04f, -thirdPersonDistance);
            float desired = offset.magnitude;
            Vector3 direction = offset / desired;
            // Cover the near-plane corners, including very wide monitor aspect ratios.
            float halfHeight = viewCamera.nearClipPlane * Mathf.Tan(viewCamera.fieldOfView * Mathf.Deg2Rad * .5f);
            float radius = Mathf.Max(.20f, halfHeight * Mathf.Sqrt(1 + viewCamera.aspect * viewCamera.aspect) + .04f);
            int count = Physics.SphereCastNonAlloc(pivot, radius, direction, cameraHits,
                desired, cameraCollisionMask, QueryTriggerInteraction.Ignore);
            float clearDistance = desired;
            for (int i = 0; i < count; i++)
            {
                var hit = cameraHits[i];
                if (!hit.collider || hit.collider == body || hit.transform.IsChildOf(transform)) continue;
                clearDistance = Mathf.Min(clearDistance, Mathf.Max(.02f, hit.distance - .06f));
            }
            // A full buffer is uncommon; use all hits rather than overlooking a nearer wall.
            if (count == cameraHits.Length)
            {
                foreach (var hit in Physics.SphereCastAll(pivot, radius, direction, desired,
                    cameraCollisionMask, QueryTriggerInteraction.Ignore))
                {
                    if (!hit.collider || hit.collider == body || hit.transform.IsChildOf(transform)) continue;
                    clearDistance = Mathf.Min(clearDistance, Mathf.Max(.02f, hit.distance - .06f));
                }
            }
            // Retract immediately at an obstacle; ease out when the wall clears.
            cameraDistance = snap || clearDistance < cameraDistance ? clearDistance :
                Mathf.Lerp(cameraDistance, clearDistance, 1 - Mathf.Exp(-12f * Time.deltaTime));
            viewCamera.transform.SetPositionAndRotation(pivot + direction * cameraDistance, rotation);
        }

        void MoveWithCollisionSteps(Vector3 displacement)
        {
            // Keep each capsule sweep shorter than its radius, even at super speed.
            float maxStep = Mathf.Max(.05f, Mathf.Min(.25f, body.radius * .75f));
            int count = Mathf.Max(1, Mathf.CeilToInt(displacement.magnitude / maxStep));
            Vector3 step = displacement / count;
            for (int i = 0; i < count; i++)
            {
                CollisionFlags flags = body.Move(step);
                if ((flags & CollisionFlags.Above) != 0 && step.y > 0)
                {
                    verticalVelocity.y = 0;
                    step.y = 0;
                }
                if ((flags & CollisionFlags.Below) != 0 && step.y < 0)
                    verticalVelocity.y = -2f;
            }
        }

        void ToggleFly()
        {
            if (!flying)
            {
                savedPosition = transform.position;
                flying = true;
                body.enabled = false;
            }
            else
            {
                // Return to the last walking location, so inspection cannot place the capsule inside a roof.
                flying = false;
                transform.position = savedPosition;
                verticalVelocity = Vector3.zero;
                body.enabled = true;
            }
            orbitYaw = 0;
            UpdateViewCamera(true);
        }

        void ToggleOverhead()
        {
            overhead = !overhead;
            overheadCamera.enabled = overhead;
            viewCamera.enabled = !overhead;
            if (overhead) overheadCamera.orthographicSize = Mathf.Max(worldDepth * .53f, worldWidth / (2f * overheadCamera.aspect) * 1.06f);
            LockCursor(!overhead);
        }

        void Respawn()
        {
            Teleport(spawnPosition);
        }

        public void Teleport(Vector3 destination)
        {
            body.enabled = false;
            flying = false;
            transform.position = destination;
            savedPosition = destination;
            verticalVelocity = Vector3.zero;
            body.enabled = true;
            orbitYaw = 0;
            UpdateViewCamera(true);
        }

        static void LockCursor(bool locked)
        {
            Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !locked;
        }

        void OnGUI()
        {
            if (showHelp)
            {
                GUI.Box(new Rect(16, 16, 750, 210), "TURKU — HELP & CREDITS");
                GUI.Label(new Rect(30, 43, 700, 25), "WASD walk  |  Mouse look  |  Shift super speed  |  Hold Space to jump");
                GUI.Label(new Rect(30, 66, 535, 25), "F fly / return  |  Q/E down/up  |  M overhead  |  R reset");
                GUI.Label(new Rect(30, 89, 725, 25), "N day/night  |  F2 real time  |  [ ] time speed  |  Esc mouse  |  F1 help");
                GUI.Label(new Rect(30, 112, 725, 25), "V first/third person  |  Alt + mouse orbit character  |  Wheel camera distance");
                if (clock) GUI.Label(new Rect(30, 139, 725, 25), clock.ClockLabel);
                GUI.Label(new Rect(30, 164, 725, 22), "1 unit = 1 metre | Modified EU-DEM / Copernicus elevation | Details estimated");
                if (GUI.Button(new Rect(30, 191, 390, 22), "Map © OpenStreetMap contributors · ODbL 1.0"))
                    Application.OpenURL("https://www.openstreetmap.org/copyright");
            }
            if (!thirdPerson && !overhead && !flying && Cursor.lockState == CursorLockMode.Locked)
                GUI.Label(new Rect(Screen.width / 2f - 4, Screen.height / 2f - 10, 12, 20), "+");
        }
    }
}

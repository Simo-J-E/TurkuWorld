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
        CharacterController body;
        ShoreRecovery shoreRecovery;
        Vector3 verticalVelocity;
        Vector3 savedPosition;
        float pitch;
        bool flying;
        bool overhead;
        bool showHelp = true;

        void Awake()
        {
            body = GetComponent<CharacterController>();
            shoreRecovery = FindFirstObjectByType<ShoreRecovery>();
            if (!viewCamera) viewCamera = GetComponentInChildren<Camera>();
            if (spawnPosition == Vector3.zero) spawnPosition = transform.position;
            savedPosition = transform.position;
            if (overheadCamera) overheadCamera.enabled = false;
            LockCursor(true);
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
            if (capturedThisFrame) LockCursor(true);
            if (keyboard?.f1Key.wasPressedThisFrame == true) showHelp = !showHelp;
            if (keyboard?.rKey.wasPressedThisFrame == true) Respawn();
            if (keyboard?.fKey.wasPressedThisFrame == true && !overhead) ToggleFly();
            if (keyboard?.mKey.wasPressedThisFrame == true && overheadCamera) ToggleOverhead();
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
            transform.Rotate(0, look.x * mouseSensitivity * .1f, 0);
            pitch = Mathf.Clamp(pitch - look.y * mouseSensitivity * .1f, -88f, 88f);
            viewCamera.transform.localRotation = Quaternion.Euler(pitch, 0, 0);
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
                GUI.Box(new Rect(16, 16, 750, 101), "TURKU");
                GUI.Label(new Rect(30, 43, 700, 25), "WASD walk  |  Mouse look  |  Shift super speed  |  Hold Space to jump");
                GUI.Label(new Rect(30, 66, 535, 25), "F fly / return  |  Q/E down/up  |  M overhead  |  R reset");
                GUI.Label(new Rect(30, 89, 725, 25), "N day/night  |  F2 real time  |  [ ] time speed  |  Esc mouse  |  F1 help");
            }
            GUI.Label(new Rect(18, Screen.height - 48, Screen.width - 36, 22), "1 unit = 1 metre  |  Elevation: EU-DEM / Copernicus, modified  |  Details partly estimated");
            if (GUI.Button(new Rect(18, Screen.height - 25, 390, 22), "Map © OpenStreetMap contributors · ODbL 1.0"))
                Application.OpenURL("https://www.openstreetmap.org/copyright");
            if (!overhead && !flying && Cursor.lockState == CursorLockMode.Locked)
                GUI.Label(new Rect(Screen.width / 2f - 4, Screen.height / 2f - 10, 12, 20), "+");
        }
    }
}

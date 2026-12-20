# Native Quest VR port — development stage 2

The Android probe build is not an immersive VR build. It checks the Android OpenXR
loader, headset system, recommended eye image sizes and Vulkan version range.
The stage-2 branch keeps the current diagnostic packaging separate from rendering
development. This change only shares the existing Windows stereo camera math
with future Android code; the application does not open an Android XR session.

## Integration boundaries

1. Confirm the probe on a physical Quest and preserve its report.
2. Create and validate an OpenXR Vulkan graphics binding on the live Android
   activity. Select the physical device requested by the runtime. Ensure the
   renderer and runtime agree on the Vulkan instance, device, queue, features,
   image usage and ownership. Do not copy the D3D12-specific synchronization.
3. Add a dedicated lifecycle-managed frame loop and stereo swapchain: READY,
   STOPPING, loss, wait/begin/end frame, valid predicted poses, acquire/wait/release
   images and submit projection layers. Release images and complete frames even
   on recoverable rendering errors; do not retain runtime images past destruction.
4. Use the shared `omsi_xr::stereo` functions with the two runtime poses, asymmetric
   fields of view and seated recenter; call the existing `render_xr_eye` renderer
   path. Ensure simulation advances once per display frame, not once per eye.
5. Implement input, recentering, menu/navigation and cockpit controls. Validate
   Bluetooth gamepad first; then Quest controllers and hands as distinct tasks.
6. Profile actual simulation and rendering separately on the headset. An observed
   84–87 ms tablet frame with 61–65% attributed to simulation does not establish
   headset performance. At 72 Hz the frame budget is about 13.9 ms. Use
   distance-dependent passenger/traffic update rates, render LOD, shadow reuse,
   and resolution adaptation where measured to help. Keep density separate from
   view distance and do not assume a guaranteed frame rate.

## Content and updates

Only the engine is built. No proprietary maps, buses or textures are bundled.
The existing user-supplied shared openOMSI content folder must remain intact.
When moving to another physical device, copy the owned content once; do not
assume a tablet folder is automatically visible in the headset. A diagnostic
copy uses a separate package so it cannot overwrite the normal game. Future
in-place updates will need a consistent signing key; never put a private key in
the repository. Confirm storage access and the exact content folder on the
physical headset before adding any migration logic.

## Acceptance checks

- Shared camera tests for correct eye separation at large world coordinates,
  asymmetric reversed-depth projection, and a seated yaw reset.
- Existing Windows zoom stereo regression remains available.
- On-device test: immersive mode, valid head tracking in both eyes, pause/resume,
  neutral head orientation, no asset loss, no double simulation step.
- Measure a busy stop and an open road with consistent map/time/weather/density;
  record frame time, simulation time, GPU time and thermal behavior.

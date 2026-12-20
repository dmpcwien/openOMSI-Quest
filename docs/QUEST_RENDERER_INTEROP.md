# Quest renderer interop – 0.1.4 diagnostic

This Android ARM64 test reuses the existing engine without bundling any game assets. It discovers the native OpenXR runtime, requests the runtime-selected Vulkan physical device, and creates Vulkan objects with XR_KHR_vulkan_enable2. The wgpu HAL wraps these objects with matching device features and extensions. An 8×8 stereo-layer clear/readback checks both eye buffers; an inactive OpenXR session then binds the very same device and queue. A custom device-provider entry point is added to the renderer for later integration.

The report is written to quest-interop-probe.json in the selected content folder. Success means the test pixels and inactive session worked, not that the full game has rendered in VR. No real gameplay frames, tracking updates, XR composition or controllers are implemented by this diagnostic. The normal Android and PC builds keep their default device creation path. The diagnostic has a separate package (org.openomsi.questinterop) and does not change content or require a new copy of user assets.

Next: integrate the existing renderer's stereo pass with acquired swapchain images and the Android XR lifecycle; test in-headset frame presentation and tracking; profile gameplay at the headset's refresh rate on real hardware. A runtime test on the Quest is necessary before any claims of working immersive VR.

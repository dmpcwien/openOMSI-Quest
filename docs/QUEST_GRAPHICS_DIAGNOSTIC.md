# Quest graphics diagnostic 0.1.3

This build installs beside both the regular game and the 0.1.2 diagnostic
(`org.openomsi.questgraphics`). It is still a panel diagnostic, not native
immersive VR. It does not acquire or present headset images.

The runtime is queried for the headset capabilities as before. In addition,
the test attempts to create a Vulkan instance through OpenXR, select the
runtime's GPU and graphics queue, create the runtime-approved Vulkan device,
create an inactive OpenXR session, and allocate a small two-layer color
swapchain. No session is begun, no GPU commands are submitted, and no
runtime-owned images are destroyed by application code. Temporary objects
are released before the regular Android launcher starts.

Find `quest-graphics-probe.json` in the same content folder reported by the
app. The nested `graphics_check` field includes the last attempted stage,
GPU, formats, and the number of images if the allocation succeeds. If the
graphics handshake fails, the ordinary capability information remains in
the report. A successful result does not yet verify frame rendering, the
renderer device interop, or head tracking. A failure at session creation
could be caused by the panel activity's runtime restrictions.

No routes, buses or proprietary game assets are bundled or copied into the
diagnostic. Do not remove the shared content folder when testing another build.
These isolated diagnostic packages may be signed with separate temporary keys
when a persistent signing secret is not configured.

The next development milestone is the real headset activity lifecycle and
Vulkan/wgpu device interoperability. The rendering path must use the exact
runtime-selected device and correctly coordinate swapchain layouts and queue
ownership; the temporary device used here is not shared with the game engine.

# Quest 0.1.5 projection diagnostic

A separate experimental Quest 3/3S immersive activity. Uses the stage 4 OpenXR Vulkan/wgpu adapter and existing asymmetric eye projection. Borrows runtime-owned images, draws a stationary grid and wireframe cube into each eye from its own pose, waits for GPU completion and submits a projection layer. Handles XR READY, STOPPING, EXITING and LOSS_PENDING and pumps Android NativeActivity events. Eye resolution is 75% of recommendation, capped at 1536 per dimension. No game renderer, controller actions, or game assets.

Test seated, remove the headset if uncomfortable, exit via the system menu. The cube should remain fixed in space when you turn your head slowly. A physical headset is required to verify correct presentation.

The report quest-present-report.json is written to the package's external files directory (or internal files when external storage is not available). submitted_stereo_frames counts successful projection submissions; this does not prove correct perceived imagery or game performance. Send the JSON plus any visual symptoms. The package org.openomsi.questpresent does not replace previous packages and does not touch the user's map/bus content.

Next: connect the real game scene renderer and control actions once the immersive projection path is validated, then profile simulation and graphics.

References: Khronos OpenXR Vulkan graphics binding contract and Meta Android manifest settings (immersive launch category).

//! openOMSI in a PC VR headset: the OpenXR session on Windows (Direct3D 12 swapchains shared
//! with the renderer's wgpu device, the desktop mirror) and the cockpit navigator's placement
//! in the headset. Nothing here knows the game's `App`: the app opens a session, hands it the
//! scene to draw each frame and edits the placements.

pub mod navigator;
pub mod stereo;
#[cfg(all(target_os = "android", feature = "quest-probe"))]
pub mod quest_probe;
#[cfg(all(target_os = "android", feature = "quest-graphics"))]
mod quest_graphics;
#[cfg(all(target_os = "android", feature = "quest-interop"))]
mod quest_interop;
#[cfg(all(target_os = "android", feature = "quest-present"))]
pub mod quest_present;
#[cfg(windows)]
pub mod openxr;

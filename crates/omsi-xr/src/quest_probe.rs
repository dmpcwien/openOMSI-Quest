// SPDX-License-Identifier: AGPL-3.0-only
//! Android OpenXR capability discovery, optionally testing inactive graphics objects.
//! No frame loop or VR output yet.
//! The caller uses the live NativeActivity on the Android application thread.
use anyhow::{Context, Result, bail};
use openxr as xr;
use serde::Serialize;
use std::ffi::c_void;

#[derive(Debug, Serialize)]
pub struct EyeCapabilities {
    pub recommended_width: u32,
    pub recommended_height: u32,
    pub max_width: u32,
    pub max_height: u32,
    pub recommended_samples: u32,
}

#[derive(Debug, Serialize)]
pub struct Capabilities {
    pub runtime_name: String,
    pub runtime_version: String,
    pub system_name: String,
    pub vulkan_min_version: String,
    pub vulkan_max_version: String,
    pub eyes: Vec<EyeCapabilities>,
    #[cfg(feature = "quest-graphics")]
    pub(crate) graphics_check: crate::quest_graphics::GraphicsReport,
    #[cfg(feature = "quest-interop")]
    pub(crate) interop_check: crate::quest_interop::InteropReport,
}

/// Detect the native runtime and its stereo/Vulkan requirements.
///
/// # Safety
/// Both pointers must be valid JNI handles from the same live Android activity.
/// The caller must keep them valid until this function returns.
pub unsafe fn probe(vm: *mut c_void, activity: *mut c_void, _android_sdk_version: u32) -> Result<Capabilities> {
    if vm.is_null() || activity.is_null() {
        bail!("missing Android VM or activity");
    }
    let platform = unsafe { xr::AndroidPlatformInfo::new(vm.cast(), activity.cast()) };
    let entry = xr::Entry::linked(&platform).context("initialize Android OpenXR loader")?;
    let available = entry.enumerate_extensions().context("enumerate OpenXR extensions")?;
    if !available.khr_android_create_instance {
        bail!("runtime lacks XR_KHR_android_create_instance");
    }
    if !available.khr_vulkan_enable2 {
        bail!("runtime lacks XR_KHR_vulkan_enable2");
    }
    let mut extensions = xr::ExtensionSet::default();
    extensions.khr_android_create_instance = true;
    extensions.khr_vulkan_enable2 = true;
    let instance = entry.create_instance(
        &xr::ApplicationInfo {
            application_name: "openOMSI Quest Probe",
            application_version: 1,
            engine_name: "openOMSI",
            engine_version: 1,
            api_version: xr::Version::new(1, 0, 0),
        },
        &extensions,
        &[],
        &platform,
    ).context("create Android OpenXR instance")?;
    let runtime = instance.properties().context("read runtime properties")?;
    let system = instance.system(xr::FormFactor::HEAD_MOUNTED_DISPLAY)
        .context("find head-mounted display")?;
    let properties = instance.system_properties(system).context("read headset properties")?;
    let requirements = instance.graphics_requirements::<xr::Vulkan>(system)
        .context("query Vulkan requirements")?;
    let views = instance.enumerate_view_configuration_views(
        system, xr::ViewConfigurationType::PRIMARY_STEREO,
    ).context("query recommended stereo eye sizes")?;
    if views.len() != 2 {
        bail!("expected 2 stereo views, got {}", views.len());
    }
    let eyes = views.iter().map(|view| EyeCapabilities {
        recommended_width: view.recommended_image_rect_width,
        recommended_height: view.recommended_image_rect_height,
        max_width: view.max_image_rect_width,
        max_height: view.max_image_rect_height,
        recommended_samples: view.recommended_swapchain_sample_count,
    }).collect();
    #[cfg(feature = "quest-graphics")]
    let graphics_check = crate::quest_graphics::check(
        &instance,
        system,
        requirements,
        views.iter().map(|v| v.max_image_rect_width).min().unwrap_or(0).min(256),
        views.iter().map(|v| v.max_image_rect_height).min().unwrap_or(0).min(256),
    );
    #[cfg(feature = "quest-interop")]
    let interop_check = crate::quest_interop::check(&instance, system, requirements, _android_sdk_version);
    Ok(Capabilities {
        runtime_name: runtime.runtime_name,
        runtime_version: runtime.runtime_version.to_string(),
        system_name: properties.system_name,
        vulkan_min_version: requirements.min_api_version_supported.to_string(),
        vulkan_max_version: requirements.max_api_version_supported.to_string(),
        eyes,
        #[cfg(feature = "quest-graphics")]
        graphics_check,
        #[cfg(feature = "quest-interop")]
        interop_check,
    })
}

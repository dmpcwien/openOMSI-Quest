// SPDX-License-Identifier: AGPL-3.0-only
//! Android-only Vulkan graphics handshake with OpenXR. This deliberately does
//! not start a session, acquire an image, or submit a frame.
use anyhow::{Context, Result, bail};
use ash::{vk, vk::Handle};
use openxr as xr;
use serde::Serialize;

#[derive(Debug, Serialize)]
pub(crate) struct GraphicsReport {
    pub status: &'static str,
    pub stage: &'static str,
    pub error: Option<String>,
    pub gpu_name: Option<String>,
    pub gpu_api_version: Option<String>,
    pub queue_family: Option<u32>,
    pub formats: Vec<i64>,
    pub selected_format: Option<i64>,
    pub width: Option<u32>,
    pub height: Option<u32>,
    pub layers: u32,
    pub image_count: Option<usize>,
}

// The Vulkan loader (ash::Entry) must outlive this owner. Session, frame
// handles and swapchain are declared later and are dropped before this owner,
// including on an error path. No application GPU work is submitted.
struct VkOwner {
    instance: ash::Instance,
    device: Option<ash::Device>,
}

impl Drop for VkOwner {
    fn drop(&mut self) {
        unsafe {
            if let Some(device) = self.device.take() {
                device.destroy_device(None);
            }
            self.instance.destroy_instance(None);
        }
    }
}

pub(crate) fn check(
    xr_instance: &xr::Instance,
    system: xr::SystemId,
    requirements: xr::vulkan::Requirements,
    width: u32,
    height: u32,
) -> GraphicsReport {
    let mut report = GraphicsReport {
        status: "failed",
        stage: "vulkan_version",
        error: None,
        gpu_name: None,
        gpu_api_version: None,
        queue_family: None,
        formats: Vec::new(),
        selected_format: None,
        width: None,
        height: None,
        layers: 2,
        image_count: None,
    };
    match check_inner(xr_instance, system, requirements, width, height, &mut report) {
        Ok(()) => {
            report.status = "graphics_objects_created";
            report.stage = "complete";
        }
        Err(error) => {
            log::warn!("Quest graphics check at {}: {error:#}", report.stage);
            report.error = Some(format!("{error:#}"));
        }
    }
    report
}

fn check_inner(
    xr_instance: &xr::Instance,
    system: xr::SystemId,
    requirements: xr::vulkan::Requirements,
    width: u32,
    height: u32,
    report: &mut GraphicsReport,
) -> Result<()> {
    // Use a supported Vulkan version rather than assuming a particular Quest model.
    let target = xr::Version::new(1, 1, 0)
        .max(requirements.min_api_version_supported)
        .min(requirements.max_api_version_supported);
    if target < requirements.min_api_version_supported || target.major() != 1 {
        bail!("unsupported Vulkan version range: {:?}", requirements);
    }
    let api_version = vk::make_api_version(
        0,
        u32::from(target.major()),
        u32::from(target.minor()),
        target.patch() as u32,
    );
    // All Vulkan calls below use handles created through the runtime-selected
    // device path. Vulkan and OpenXR own different objects; the Vulkan instance
    // and device remain live until all XR resources have been destroyed.
    unsafe {
        report.stage = "load_vulkan";
        let entry = ash::Entry::load().context("load Vulkan on Android")?;
        let loader_version = entry
            .try_enumerate_instance_version()
            .context("query Vulkan loader version")?
            .unwrap_or(vk::API_VERSION_1_0);
        if loader_version < api_version {
            bail!("Vulkan loader does not support requested version {target}");
        }

        report.stage = "create_vulkan_instance";
        let app_info = vk::ApplicationInfo::default().api_version(api_version);
        let create_info = vk::InstanceCreateInfo::default().application_info(&app_info);
        let raw_instance = xr_instance
            .create_vulkan_instance(
                system,
                std::mem::transmute(entry.static_fn().get_instance_proc_addr),
                (&create_info as *const vk::InstanceCreateInfo<'_>).cast(),
            )
            .context("OpenXR create Vulkan instance")?
            .map_err(vk::Result::from_raw)
            .context("Vulkan create instance")?;
        let mut owner = VkOwner {
            instance: ash::Instance::load(
                entry.static_fn(),
                vk::Instance::from_raw(raw_instance as _),
            ),
            device: None,
        };
        report.stage = "select_physical_device";
        let physical = vk::PhysicalDevice::from_raw(
            xr_instance
                .vulkan_graphics_device(system, owner.instance.handle().as_raw() as _)
                .context("runtime select Vulkan physical device")? as _,
        );
        let properties = owner.instance.get_physical_device_properties(physical);
        report.gpu_name = Some(
            std::ffi::CStr::from_ptr(properties.device_name.as_ptr())
                .to_string_lossy()
                .into_owned(),
        );
        report.gpu_api_version = Some(format!(
            "{}.{}.{}",
            vk::api_version_major(properties.api_version),
            vk::api_version_minor(properties.api_version),
            vk::api_version_patch(properties.api_version)
        ));
        if properties.api_version < api_version {
            bail!("runtime-selected GPU does not support requested Vulkan version");
        }
        let family = owner
            .instance
            .get_physical_device_queue_family_properties(physical)
            .iter()
            .position(|q| q.queue_count > 0 && q.queue_flags.contains(vk::QueueFlags::GRAPHICS))
            .context("runtime-selected GPU has no graphics queue")? as u32;
        report.queue_family = Some(family);

        report.stage = "create_vulkan_device";
        let priorities = [1.0];
        let queues = [vk::DeviceQueueCreateInfo::default()
            .queue_family_index(family)
            .queue_priorities(&priorities)];
        let create_info = vk::DeviceCreateInfo::default().queue_create_infos(&queues);
        let raw_device = xr_instance
            .create_vulkan_device(
                system,
                std::mem::transmute(entry.static_fn().get_instance_proc_addr),
                physical.as_raw() as _,
                (&create_info as *const vk::DeviceCreateInfo<'_>).cast(),
            )
            .context("OpenXR create Vulkan device")?
            .map_err(vk::Result::from_raw)
            .context("Vulkan create device")?;
        owner.device = Some(ash::Device::load(
            owner.instance.fp_v1_0(),
            vk::Device::from_raw(raw_device as _),
        ));
        let device = owner.device.as_ref().context("Vulkan device missing")?;

        report.stage = "create_xr_session";
        // Session creation only. Do not call begin or wait_frame: this is still
        // a panel-based diagnostic and must not take over the user's view.
        let (session, _waiter, _stream) = xr_instance
            .create_session::<xr::Vulkan>(
                system,
                &xr::vulkan::SessionCreateInfo {
                    instance: owner.instance.handle().as_raw() as _,
                    physical_device: physical.as_raw() as _,
                    device: device.handle().as_raw() as _,
                    queue_family_index: family,
                    queue_index: 0,
                },
            )
            .context("create inactive OpenXR Vulkan session")?;

        report.stage = "choose_swapchain_format";
        let formats = session
            .enumerate_swapchain_formats()
            .context("enumerate OpenXR Vulkan swapchain formats")?;
        report.formats = formats.iter().map(|&format| format as i64).collect();
        let format = [
            vk::Format::R8G8B8A8_SRGB,
            vk::Format::B8G8R8A8_SRGB,
            vk::Format::R8G8B8A8_UNORM,
            vk::Format::B8G8R8A8_UNORM,
        ]
        .into_iter()
        .find(|f| formats.contains(&(f.as_raw() as _)))
        .context("no compatible RGBA/BGRA color format")?;
        report.selected_format = Some(i64::from(format.as_raw()));

        report.stage = "create_stereo_swapchain";
        if width == 0 || height == 0 {
            bail!("runtime returned an invalid eye image size");
        }
        // A tiny diagnostic allocation, not the full eye resolution. This only
        // checks array support and that the runtime returns Vulkan images.
        let swapchain = session
            .create_swapchain(&xr::SwapchainCreateInfo {
                create_flags: xr::SwapchainCreateFlags::EMPTY,
                usage_flags: xr::SwapchainUsageFlags::COLOR_ATTACHMENT,
                format: format.as_raw() as _,
                sample_count: 1,
                width,
                height,
                face_count: 1,
                array_size: 2,
                mip_count: 1,
            })
            .context("create two-layer diagnostic swapchain")?;
        report.width = Some(width);
        report.height = Some(height);
        report.stage = "enumerate_stereo_images";
        let images = swapchain.enumerate_images().context("enumerate XR images")?;
        if images.is_empty() || images.iter().any(|&image| image == 0) {
            bail!("runtime returned no usable Vulkan swapchain images");
        }
        report.image_count = Some(images.len());
        // The image handles are owned by OpenXR. Nothing here destroys them.
        // On return: swapchain, XR frame/session handles, VkOwner, loader.
        Ok(())
    }
}
